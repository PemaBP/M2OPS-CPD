
import argparse
import json
import time
from pathlib import Path

from gazette.generative_naming import generate_theme_name


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=20,
    )

    args = parser.parse_args()

    if args.limit <= 0:
        parser.error("--limit doit être positif")

    data = json.loads(
        Path(
            "artefacts/analyse_representants_enrichie.json"
        ).read_text(encoding="utf-8")
    )

    baseline = json.loads(
        Path(
            "artefacts/comparaison_nommage_qwen_3b.json"
        ).read_text(encoding="utf-8")
    )

    extractive = json.loads(
        Path(
            "artefacts/comparaison_nommage.json"
        ).read_text(encoding="utf-8")
    )

    if (
        data["run_id"] != baseline["run_id"]
        or data["run_id"] != extractive["run_id"]
    ):
        raise RuntimeError(
            "Les expérimentations ne concernent pas le même run"
        )

    previous_by_label = {
        theme["label"]: theme
        for theme in baseline["themes"]
    }

    extractive_by_label = {
        theme["label"]: theme
        for theme in extractive["themes"]
    }

    themes = data["themes"][:args.limit]

    results = []
    started = time.perf_counter()

    print("=" * 90)
    print("COMPARAISON DU NOMMAGE GENERATIF ENRICHI")
    print("=" * 90)
    print("Run :", data["run_id"])
    print("Thèmes à analyser :", len(themes))

    for index, theme in enumerate(themes, start=1):
        previous = previous_by_label.get(
            theme["label"],
            {},
        )

        old_extractive = extractive_by_label.get(
            theme["label"],
            {},
        )

        generated = generate_theme_name(
            theme["representants"],
            keywords=theme["mots_cles"],
            cluster_size=theme["taille"],
        )

        result = {
            "label": theme["label"],
            "taille": theme["taille"],
            "mots_cles": theme["mots_cles"],
            "nom_tfidf": theme["nom_actuel"],
            "nom_extractif": old_extractive.get(
                "nouveau_nom"
            ),
            "nom_qwen_3b_v1": previous.get(
                "nom_generatif"
            ),
            "nom_qwen_3b_v2": generated["nom"],
            "generation": generated,
            "representants": theme["representants"],
        }

        results.append(result)

        print("\n" + "-" * 90)
        print(f"Thème {index}/{len(themes)}")
        print("Articles :", theme["taille"])
        print("Représentants :", len(theme["representants"]))
        print("Mots-clés :", ", ".join(theme["mots_cles"]))
        print("TF-IDF :", result["nom_tfidf"])
        print("EXTRACTIF :", result["nom_extractif"])
        print("QWEN 3B V1 :", result["nom_qwen_3b_v1"])
        print("QWEN 3B V2 :", result["nom_qwen_3b_v2"])
        print("Durée :", generated["duree_secondes"], "s")
        print("Fallback :", generated["fallback"])

    duration = round(
        time.perf_counter() - started,
        2,
    )

    fallbacks = sum(
        item["generation"]["fallback"]
        for item in results
    )

    summary = {
        "run_id": data["run_id"],
        "nombre_themes": len(results),
        "nombre_generations": len(results) - fallbacks,
        "nombre_fallbacks": fallbacks,
        "duree_totale_secondes": duration,
        "duree_moyenne_secondes": round(
            duration / max(len(results), 1),
            2,
        ),
        "themes": results,
    }

    output = Path(
        "artefacts/comparaison_nommage_qwen_3b_v2.json"
    )

    output.write_text(
        json.dumps(
            summary,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\n" + "=" * 90)
    print("BILAN")
    print("=" * 90)
    print("Thèmes :", len(results))
    print("Générations réussies :", len(results) - fallbacks)
    print("Fallbacks :", fallbacks)
    print("Durée totale :", duration, "s")
    print(
        "Durée moyenne :",
        summary["duree_moyenne_secondes"],
        "s/thème",
    )
    print("Résultats :", output)


if __name__ == "__main__":
    main()
