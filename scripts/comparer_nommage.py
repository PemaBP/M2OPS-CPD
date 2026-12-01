
import json
from pathlib import Path

from gazette.editorial_naming import (
    build_editorial_name,
)


def main():
    source = Path(
        "artefacts/analyse_representants.json"
    )

    data = json.loads(
        source.read_text(encoding="utf-8")
    )

    results = []

    for theme in data["themes"]:
        old_name = theme["nom_actuel"]

        new_name = build_editorial_name(
            theme["representants"],
            fallback=old_name,
        )

        results.append(
            {
                "label": theme["label"],
                "taille": theme["taille"],
                "ancien_nom": old_name,
                "nouveau_nom": new_name,
                "representants": theme["representants"],
            }
        )

    print("=" * 90)
    print("COMPARAISON DU NOMMAGE DES THEMES")
    print("=" * 90)
    print("Run :", data["run_id"])
    print("Nombre de thèmes :", len(results))

    for theme in results[:20]:
        print("\n" + "-" * 90)
        print("Articles :", theme["taille"])
        print("AVANT :", theme["ancien_nom"])
        print("APRES :", theme["nouveau_nom"])

    output = Path(
        "artefacts/comparaison_nommage.json"
    )

    output.write_text(
        json.dumps(
            {
                "run_id": data["run_id"],
                "nombre_themes": len(results),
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
