
import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from gazette.alerts import send_alert
from gazette.database import get_connection

MAX_REJECTION_RATE = 80.0


def evaluate_quality(
    future_dates,
    empty_titles,
    stats,
    threshold=MAX_REJECTION_RATE,
):
    """Évalue les indicateurs de qualité."""
    violations = []
    rates = {}

    if future_dates > 0:
        violations.append({
            "controle": "Q01_dates_futures",
            "message": f"{future_dates} article(s) daté(s) dans le futur",
            "valeur": future_dates,
            "seuil": 0,
        })

    if empty_titles > 0:
        violations.append({
            "controle": "Q02_titres_vides",
            "message": f"{empty_titles} article(s) sans titre",
            "valeur": empty_titles,
            "seuil": 0,
        })

    for source, counts in sorted(stats["par_source"].items()):
        total = counts["entrants"]
        rejected = counts["rejetes"]

        if total == 0:
            continue

        rate = rejected / total * 100
        rates[source] = round(rate, 2)

        if rate > threshold:
            violations.append({
                "controle": "Q03_taux_rejet",
                "source": source,
                "message": (
                    f"{source} : taux de rejet de {rate:.2f} %"
                ),
                "valeur": round(rate, 2),
                "seuil": threshold,
            })

    return {
        "statut": "ECHEC" if violations else "OK",
        "dates_futures": future_dates,
        "titres_vides": empty_titles,
        "taux_rejet_par_source": rates,
        "nombre_violations": len(violations),
        "violations": violations,
    }


def check_quality(stats):
    """Contrôle les articles propres dans PostgreSQL."""
    now = datetime.now(UTC)

    with get_connection() as conn:
        counts = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                COUNT(*) FILTER (
                    WHERE publie_le > %s
                ) AS dates_futures,
                COUNT(*) FILTER (
                    WHERE titre IS NULL
                    OR titre ~ '^[[:space:]]*$'
                ) AS titres_vides
            FROM articles_propres
            """,
            (now,),
        ).fetchone()

    result = evaluate_quality(
        future_dates=counts["dates_futures"],
        empty_titles=counts["titres_vides"],
        stats=stats,
    )

    result["date_controle"] = now.isoformat()
    result["date_passage"] = stats["date"]
    result["articles_propres_total"] = counts["total"]

    print(json.dumps(result, ensure_ascii=False, indent=2))

    return result



def main():
    parser = argparse.ArgumentParser(
        description="Contrôle opérationnel de qualité"
    )

    parser.add_argument(
        "rapport",
        type=Path,
        help="Chemin du rapport JSON du nettoyage",
    )

    args = parser.parse_args()

    stats = json.loads(
        args.rapport.read_text(encoding="utf-8")
    )

    result = check_quality(stats)

    if result["statut"] == "ECHEC":
        send_alert(result)
        return 1

    return 0



if __name__ == "__main__":
    raise SystemExit(main())
