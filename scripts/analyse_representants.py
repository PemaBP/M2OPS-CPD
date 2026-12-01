
import argparse
import json
from pathlib import Path

import numpy as np

from gazette.database import get_connection
from gazette.embeddings import (
    build_article_text,
    compute_input_hash,
)
from gazette.representatives import (
    select_cluster_representatives,
)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--run-id", default=None)
    parser.add_argument("--top-k", type=int, default=10)

    args = parser.parse_args()

    if args.top_k <= 0:
        parser.error("--top-k doit être positif")

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                id,
                modele_embedding,
                version_embedding,
                parametres,
                nombre_articles
            FROM runs
            WHERE statut = 'succes'
                AND (%s::uuid IS NULL OR id = %s::uuid)
            ORDER BY debut_le DESC
            LIMIT 1
            """,
            (args.run_id, args.run_id),
        )

        run = cur.fetchone()

        if run is None:
            raise RuntimeError("Aucun run MLOps disponible")

        cur.execute(
            """
            SELECT
                ap.id,
                ap.titre,
                ap.resume,
                ap.source,
                ap.lien,
                at.label,
                t.nom AS theme,
                t.taille,
                t.mots_cles,
                e.hash_entree,
                e.vecteur
            FROM articles_themes at
            JOIN articles_propres ap
                ON ap.id = at.article_id
            JOIN themes t
                ON t.id = at.theme_id
            JOIN embeddings e
                ON e.article_id = ap.id
            WHERE at.run_id = %s
                AND at.label >= 0
                AND e.modele = %s
                AND e.version_modele = %s
            ORDER BY at.label, ap.id
            """,
            (
                run["id"],
                run["modele_embedding"],
                run["version_embedding"],
            ),
        )

        rows = cur.fetchall()

        cur.execute(
            """
            SELECT COUNT(*) AS total
            FROM articles_themes
            WHERE run_id = %s
                AND label >= 0
            """,
            (run["id"],),
        )

        expected_count = cur.fetchone()["total"]

    normalize = run["parametres"]["embedding"]["normalize"]

    articles = []
    vectors = []
    labels = []
    themes = {}
    seen = set()

    for row in rows:
        expected_hash = compute_input_hash(
            build_article_text(row),
            normalize=normalize,
        )

        if row["hash_entree"] != expected_hash:
            continue

        if row["id"] in seen:
            continue

        seen.add(row["id"])

        articles.append(
            {
                "id": row["id"],
                "titre": row["titre"],
                "resume": row["resume"],
                "source": row["source"],
                "lien": row["lien"],
            }
        )

        vectors.append(row["vecteur"])
        labels.append(row["label"])

        themes[row["label"]] = {
            "nom_actuel": row["theme"],
            "taille": row["taille"],
            "mots_cles": row["mots_cles"],
        }

    if len(articles) != expected_count:
        raise RuntimeError(
            f"Embeddings incomplets : "
            f"{len(articles)}/{expected_count}"
        )

    if not articles:
        raise RuntimeError("Aucun article classé")

    representatives = select_cluster_representatives(
        articles,
        np.asarray(vectors, dtype=np.float32),
        labels,
        top_k=args.top_k,
    )

    articles_by_id = {
        article["id"]: article
        for article in articles
    }

    results = []

    for label, selected in representatives.items():
        enriched = []

        for representative in selected:
            article = articles_by_id[
                representative["article_id"]
            ]

            enriched.append(
                {
                    **representative,
                    "resume": article["resume"] or "",
                }
            )

        results.append(
            {
                "label": label,
                **themes[label],
                "representants": enriched,
            }
        )

    results.sort(
        key=lambda item: (
            -item["taille"],
            item["label"],
        )
    )

    print("=" * 90)
    print("ANALYSE ENRICHIE DES ARTICLES REPRESENTATIFS")
    print("=" * 90)
    print("Run :", run["id"])
    print("Articles classés :", len(articles))
    print("Nombre de thèmes :", len(results))
    print("Représentants maximum :", args.top_k)

    for theme in results[:15]:
        print("\n" + "=" * 90)
        print("Thème :", theme["nom_actuel"])
        print("Nombre d'articles :", theme["taille"])
        print("Mots-clés :", ", ".join(theme["mots_cles"]))
        print("-" * 90)

        for article in theme["representants"]:
            role = (
                "ARTICLE CENTRAL"
                if article["article_central"]
                else "REPRESENTANT"
            )

            print(
                f"\n{article['rang']}. {role} "
                f"({article['similarite']:.4f})"
            )

            print("Source :", article["source"])
            print("Titre :", article["titre"])

    output = Path(
        "artefacts/analyse_representants_enrichie.json"
    )

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output.write_text(
        json.dumps(
            {
                "run_id": str(run["id"]),
                "nombre_articles_classes": len(articles),
                "nombre_themes": len(results),
                "top_k": args.top_k,
                "themes": results,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\nRésultats enregistrés dans :", output)


if __name__ == "__main__":
    main()
