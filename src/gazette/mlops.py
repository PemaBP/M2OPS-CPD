
import hashlib
import json
import os
import time
from datetime import UTC, datetime, timedelta
from importlib.metadata import version
from pathlib import Path
from uuid import uuid4

from psycopg.types.json import Jsonb

from gazette.clustering import (
    cluster_embeddings,
    compute_cluster_metrics,
)
from gazette.database import get_connection
from gazette.embeddings import (
    build_article_text,
    fetch_recent_articles,
    get_embeddings,
    load_config,
)
from gazette.naming_pipeline import name_clusters


def compute_corpus_hash(articles: list[dict]) -> str:
    payload = [
        {
            "id": article["id"],
            "text": build_article_text(article),
        }
        for article in sorted(
            articles,
            key=lambda article: article["id"],
        )
    ]

    content = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
    )

    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


def build_assignments(
    articles: list[dict],
    labels,
) -> list[dict]:
    if len(articles) != len(labels):
        raise ValueError(
            "Nombre de labels incompatible"
        )

    return [
        {
            "article_id": article["id"],
            "label": int(label),
        }
        for article, label in zip(
            articles,
            labels,
            strict=True,
        )
    ]


def write_artifacts(
    run_id: str,
    metadata: dict,
    themes: list[dict],
    assignments: list[dict],
    artifact_dir=None,
) -> dict:
    root = Path(
        artifact_dir
        or os.getenv("ARTIFACT_DIR", "artefacts")
    )

    directory = root / str(run_id)
    directory.mkdir(
        parents=True,
        exist_ok=False,
    )

    contents = {
        "metadata": metadata,
        "themes": themes,
        "assignments": assignments,
    }

    paths = {}

    for name, content in contents.items():
        path = directory / f"{name}.json"

        path.write_text(
            json.dumps(
                content,
                ensure_ascii=False,
                indent=2,
                default=str,
            ),
            encoding="utf-8",
        )

        paths[name] = str(path)

    return paths


def create_run(metadata: dict) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO runs (
                id,
                debut_le,
                fenetre_debut,
                fenetre_fin,
                nombre_articles,
                hash_entree,
                modele_embedding,
                version_embedding,
                algorithme,
                parametres,
                statut
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                'en_cours'
            )
            """,
            (
                metadata["run_id"],
                metadata["debut_le"],
                metadata["fenetre_debut"],
                metadata["fenetre_fin"],
                metadata["nombre_articles"],
                metadata["hash_entree"],
                metadata["modele_embedding"],
                metadata["version_embedding"],
                metadata["algorithme"],
                Jsonb(metadata["parametres"]),
            ),
        )


def save_results(
    run_id: str,
    themes: list[dict],
    assignments: list[dict],
    metrics: dict,
    artifacts: dict,
) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        theme_ids = {}

        for theme in themes:
            cur.execute(
                """
                INSERT INTO themes (
                    run_id,
                    label,
                    nom,
                    mots_cles,
                    taille
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    run_id,
                    theme["label"],
                    theme["nom"],
                    Jsonb(theme["mots_cles"]),
                    theme["taille"],
                ),
            )

            theme_ids[theme["label"]] = (
                cur.fetchone()["id"]
            )

        rows = [
            (
                run_id,
                assignment["article_id"],
                theme_ids.get(assignment["label"]),
                assignment["label"],
            )
            for assignment in assignments
        ]

        if rows:
            cur.executemany(
                """
                INSERT INTO articles_themes (
                    run_id,
                    article_id,
                    theme_id,
                    label
                )
                VALUES (%s, %s, %s, %s)
                """,
                rows,
            )

        cur.execute(
            """
            UPDATE runs
            SET
                fin_le = NOW(),
                metriques = %s,
                artefacts = %s,
                statut = 'succes'
            WHERE id = %s
            """,
            (
                Jsonb(metrics),
                Jsonb(artifacts),
                run_id,
            ),
        )


def mark_run_failed(
    run_id: str,
    error: str,
) -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            UPDATE runs
            SET
                fin_le = NOW(),
                statut = 'echec',
                erreur = %s
            WHERE id = %s
            """,
            (
                error[:2000],
                run_id,
            ),
        )


def run_mlops(
    config_path=None,
    reference_time=None,
) -> dict:
    started = datetime.now(UTC)
    timer = time.perf_counter()

    config = load_config(
        config_path
        or os.getenv(
            "CLUSTERING_CONFIG",
            "config/clustering.yaml",
        )
    )

    end = reference_time or started

    if end.tzinfo is None:
        raise ValueError(
            "Date de reference sans fuseau horaire"
        )

    window_hours = config["data"]["window_hours"]
    start = end - timedelta(hours=window_hours)

    articles = fetch_recent_articles(
        window_hours=window_hours,
        reference_time=end,
    )

    run_id = str(uuid4())

    metadata = {
        "run_id": run_id,
        "debut_le": started.isoformat(),
        "fenetre_debut": start.isoformat(),
        "fenetre_fin": end.isoformat(),
        "nombre_articles": len(articles),
        "hash_entree": compute_corpus_hash(articles),
        "modele_embedding": config["embedding"]["model"],
        "version_embedding": config["embedding"]["revision"],
        "algorithme": config["clustering"]["algorithm"],
        "parametres": {
            **config,
            "versions_logiciels": {
                "numpy": version("numpy"),
                "scikit-learn": version("scikit-learn"),
                "sentence-transformers": version(
                    "sentence-transformers"
                ),
            },
        },
    }

    create_run(metadata)

    try:
        if not articles:
            raise ValueError(
                "Aucun article dans la fenetre"
            )

        vectors, embedding_stats = get_embeddings(
            articles,
            config["embedding"],
        )

        clustering_start = time.perf_counter()

        labels = cluster_embeddings(
            vectors,
            config["clustering"],
        )

        metrics = compute_cluster_metrics(
            vectors,
            labels,
        )

        metrics["duree_clustering_secondes"] = round(
            time.perf_counter() - clustering_start,
            4,
        )

        themes, naming_stats = name_clusters(
            articles,
            vectors,
            labels,
            config["naming"],
        )

        metrics["nommage"] = naming_stats

        assignments = build_assignments(
            articles,
            labels,
        )

        metrics["embedding"] = embedding_stats

        metrics["duree_calcul_secondes"] = round(
            time.perf_counter() - timer,
            4,
        )

        metadata["metriques"] = metrics

        artifacts = write_artifacts(
            run_id,
            metadata,
            themes,
            assignments,
        )

        save_results(
            run_id,
            themes,
            assignments,
            metrics,
            artifacts,
        )

    except Exception as exc:
        mark_run_failed(
            run_id,
            type(exc).__name__,
        )
        raise

    result = {
        "run_id": run_id,
        "statut": "succes",
        "verdict": "non_evalue",
        "metriques": metrics,
        "artefacts": artifacts,
    }

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        )
    )

    return result


if __name__ == "__main__":
    run_mlops()
