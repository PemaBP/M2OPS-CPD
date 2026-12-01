
import hashlib
import json
import os
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import yaml

from gazette.database import get_connection


def load_config(
    path: str | Path = "config/clustering.yaml",
) -> dict:
    config = yaml.safe_load(
        Path(path).read_text(encoding="utf-8")
    )

    if not isinstance(config, dict):
        raise TypeError("Configuration YAML invalide")
    return config


def build_article_text(article: dict) -> str:
    title = (article.get("titre") or "").strip()
    summary = (article.get("resume") or "").strip()

    return "\n".join(
        part for part in (title, summary) if part
    )


def compute_input_hash(
    text: str,
    normalize: bool = True,
) -> str:
    payload = json.dumps(
        {
            "text": text,
            "normalize": normalize,
        },
        ensure_ascii=False,
        sort_keys=True,
    )

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()


def fetch_recent_articles(
    window_hours: int = 24,
    reference_time: datetime | None = None,
    limit: int | None = None,
) -> list[dict]:
    if window_hours <= 0:
        raise ValueError("Fenetre temporelle invalide")

    if limit is not None and limit <= 0:
        raise ValueError("Limite invalide")

    end = reference_time or datetime.now(UTC)

    if end.tzinfo is None:
        raise ValueError("Date sans fuseau horaire")

    start = end - timedelta(hours=window_hours)

    query = """
        SELECT
            id,
            source,
            lien,
            titre,
            resume,
            publie_le
        FROM articles_propres
        WHERE publie_le >= %s
          AND publie_le <= %s
        ORDER BY publie_le DESC, id
    """

    params = [start, end]

    if limit is not None:
        query += " LIMIT %s"
        params.append(limit)

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(query, params)
        return cur.fetchall()


def validate_vectors(
    vectors: np.ndarray,
    count: int,
    dimension: int,
    normalize: bool = True,
) -> np.ndarray:
    vectors = np.asarray(
        vectors,
        dtype=np.float32,
    )

    if vectors.shape != (count, dimension):
        raise ValueError(
            f"Dimensions invalides : {vectors.shape}"
        )

    if not np.isfinite(vectors).all():
        raise ValueError(
            "Les vecteurs contiennent des valeurs invalides"
        )

    if normalize and count > 0:
        norms = np.linalg.norm(vectors, axis=1)

        if not np.allclose(
            norms,
            1.0,
            atol=1e-5,
        ):
            raise ValueError(
                "Les vecteurs ne sont pas normalises"
            )

    return vectors


def load_embedding_model(settings: dict):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        settings["model"],
        revision=settings["revision"],
        device=settings.get("device", "cpu"),
        cache_folder=os.getenv(
            "MODEL_CACHE_DIR",
            ".cache/huggingface",
        ),
    )


def get_embeddings(
    articles: list[dict],
    settings: dict,
) -> tuple[np.ndarray, dict]:
    start = time.perf_counter()

    dimension = int(settings["dimension"])
    normalize = bool(settings.get("normalize", True))

    model_name = settings["model"]
    model_version = settings["revision"]

    if dimension <= 0:
        raise ValueError("Dimension invalide")

    if not model_version:
        raise ValueError("Revision du modele obligatoire")

    count = len(articles)

    matrix = np.empty(
        (count, dimension),
        dtype=np.float32,
    )

    stats = {
        "nombre_articles": count,
        "cache_hits": 0,
        "cache_misses": 0,
        "dimension": dimension,
        "modele": model_name,
        "version_modele": model_version,
    }

    if not articles:
        stats["duree_secondes"] = 0.0
        return matrix, stats

    texts = [
        build_article_text(article)
        for article in articles
    ]

    hashes = [
        compute_input_hash(text, normalize)
        for text in texts
    ]

    article_ids = [
        article["id"]
        for article in articles
    ]

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                article_id,
                hash_entree,
                dimension,
                vecteur
            FROM embeddings
            WHERE modele = %s
              AND version_modele = %s
              AND article_id = ANY(%s)
            """,
            (
                model_name,
                model_version,
                article_ids,
            ),
        )

        cached = {
            (row["article_id"], row["hash_entree"]): row
            for row in cur.fetchall()
        }

    missing_indices = []

    for index, article in enumerate(articles):
        key = (
            article["id"],
            hashes[index],
        )

        row = cached.get(key)

        if row is not None and row["dimension"] == dimension:
            vector = validate_vectors(
                np.asarray([row["vecteur"]]),
                count=1,
                dimension=dimension,
                normalize=normalize,
            )

            matrix[index] = vector[0]
            stats["cache_hits"] += 1
        else:
            missing_indices.append(index)

    stats["cache_misses"] = len(missing_indices)

    if missing_indices:
        model = load_embedding_model(settings)

        missing_texts = [
            texts[index]
            for index in missing_indices
        ]

        vectors = model.encode(
            missing_texts,
            batch_size=int(
                settings.get("batch_size", 32)
            ),
            normalize_embeddings=normalize,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

        vectors = validate_vectors(
            vectors,
            count=len(missing_indices),
            dimension=dimension,
            normalize=normalize,
        )

        rows = []

        for position, index in enumerate(missing_indices):
            vector = vectors[position]

            matrix[index] = vector

            rows.append(
                (
                    articles[index]["id"],
                    model_name,
                    model_version,
                    hashes[index],
                    dimension,
                    vector.tolist(),
                )
            )

        with get_connection() as conn, conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO embeddings (
                    article_id,
                    modele,
                    version_modele,
                    hash_entree,
                    dimension,
                    vecteur
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (
                    article_id,
                    modele,
                    version_modele,
                    hash_entree
                )
                DO NOTHING
                """,
                rows,
            )

    stats["duree_secondes"] = round(
        time.perf_counter() - start,
        4,
    )

    return matrix, stats
