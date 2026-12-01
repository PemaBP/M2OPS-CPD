
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


def rejection_rate(rejected, total):
    """Calcule le pourcentage de rejet."""
    if total == 0:
        return 0.0

    return round(rejected / total * 100, 2)


def build_markdown(stats):
    """Construit le rapport de qualité d'un passage."""
    rate = rejection_rate(
        stats["rejetes"],
        stats["entrants"],
    )

    lines = [
        "# Rapport de qualité",
        "",
        f"Date du passage : {stats['date']}",
        "",
        "## Bilan général",
        "",
        f"- Articles entrants : {stats['entrants']}",
        f"- Articles conservés : {stats['conserves']}",
        f"- Articles rejetés : {stats['rejetes']}",
        f"- Articles déjà traités : {stats['deja_traites']}",
        f"- Taux de rejet : {rate:.2f} %",
        "",
        "## Rejets par règle",
        "",
        "| Règle | Nombre de rejets |",
        "|---|---:|",
    ]

    rules = sorted(
        stats["par_regle"].items(),
        key=lambda item: (-item[1], item[0]),
    )

    for rule, count in rules:
        lines.append(f"| {rule} | {count} |")

    if not rules:
        lines.append("| Aucun rejet | 0 |")

    lines.extend([
        "",
        "## Résultats par source",
        "",
        "| Source | Entrants | Conservés | Rejetés | Taux |",
        "|---|---:|---:|---:|---:|",
    ])

    for source, counts in sorted(stats["par_source"].items()):
        rate = rejection_rate(
            counts["rejetes"],
            counts["entrants"],
        )

        lines.append(
            f"| {source} | {counts['entrants']} | "
            f"{counts['conserves']} | {counts['rejetes']} | "
            f"{rate:.2f} % |"
        )

    lines.extend([
        "",
        "## Top 5 des motifs de rejet",
        "",
    ])

    for index, (rule, count) in enumerate(rules[:5], start=1):
        lines.append(f"{index}. {rule} : {count} rejet(s)")

    if not rules:
        lines.append("Aucun rejet pendant ce passage.")

    lines.extend([
        "",
        "## Top 5 des articles rejetés",
        "",
    ])

    top_rejets = stats.get("top_rejets", [])

    for index, article in enumerate(top_rejets[:5], start=1):
        lines.extend([
            f"### {index}. {article['titre'] or 'Sans titre'}",
            "",
            f"- Source : {article['source']}",
            f"- Règle : {article['regle']}",
            f"- Motif : {article['motif']}",
            f"- Lien : {article['lien']}",
        ])

        if article.get("article_reference_id"):
            lines.append(
                f"- Article de référence : "
                f"{article['article_reference_id']}"
            )

        lines.append("")

    if not top_rejets:
        lines.append("Aucun article rejeté pendant ce passage.")

    return "\n".join(lines) + "\n"


def write_reports(stats, report_dir=None):
    """Archive chaque passage et alimente le rapport quotidien."""
    directory = Path(
        report_dir or os.getenv("REPORT_DIR", "rapports")
    )

    directory.mkdir(parents=True, exist_ok=True)

    date = datetime.fromisoformat(stats["date"])
    local_date = date.astimezone(ZoneInfo("Europe/Paris"))

    day = local_date.strftime("%Y-%m-%d")
    timestamp = local_date.strftime("%Y-%m-%d_%H%M%S_%f")

    markdown = build_markdown(stats)

    passage_md = directory / f"qualite-{timestamp}.md"
    passage_json = directory / f"qualite-{timestamp}.json"
    daily_md = directory / f"qualite-{day}.md"

    passage_md.write_text(markdown, encoding="utf-8")

    passage_json.write_text(
        json.dumps(stats, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    with daily_md.open("a", encoding="utf-8") as file:
        file.write(markdown)
        file.write("\n---\n\n")

    return {
        "markdown": str(passage_md),
        "json": str(passage_json),
        "quotidien": str(daily_md),
    }
