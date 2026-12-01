
import json
import os
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

from psycopg.types.json import Jsonb

from gazette.database import get_connection
from gazette.deduplication import find_duplicate
from gazette.normalization import normalize_article
from gazette.reporting import write_reports
from gazette.rules import evaluate_article


def insert_clean_article(conn, article):
    conn.execute(
        """
        INSERT INTO articles_propres (
            id, source, lien, titre, titre_normalise,
            resume, publie_le, recupere_le, rubrique
        )
        VALUES (
            %(id)s, %(source)s, %(lien)s, %(titre)s,
            %(titre_normalise)s, %(resume)s, %(publie_le)s,
            %(recupere_le)s, %(rubrique)s
        )
        ON CONFLICT (id) DO NOTHING
        """,
        {
            **article,
            "rubrique": Jsonb(article["rubrique"]),
        },
    )


def insert_rejection(
    conn,
    article,
    rule,
    reason,
    reference_id=None,
):
    conn.execute(
        """
        INSERT INTO rejets (
            article_brut_id, source, lien, titre,
            regle, motif, article_reference_id
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (article_brut_id, regle) DO NOTHING
        """,
        (
            article["id"],
            article["source"],
            article["lien"],
            article["titre"],
            rule,
            reason,
            reference_id,
        ),
    )


def clean_all(raw_dir=None):
    """Traite les articles bruts non encore examinés."""
    directory = Path(
        raw_dir or os.getenv("RAW_DATA_DIR", "articles_bruts")
    )

    if not directory.is_dir():
        raise FileNotFoundError(directory)

    now = datetime.now(UTC)

    stats = {
        "date": now.isoformat(),
        "entrants": 0,
        "conserves": 0,
        "rejetes": 0,
        "deja_traites": 0,
    }

    by_rule = Counter()
    by_source = defaultdict(Counter)
    top_rejets = []

    with get_connection() as conn:
        conn.execute(
            "SELECT pg_advisory_xact_lock(42004)"
        )

        processed = {
            row["id"]
            for row in conn.execute(
                """
                SELECT id FROM articles_propres
                UNION
                SELECT article_brut_id AS id FROM rejets
                """
            ).fetchall()
        }

        candidates = conn.execute(
            """
            SELECT id, titre
            FROM articles_propres
            ORDER BY nettoye_le, id
            """
        ).fetchall()

        pending = []

        for path in sorted(directory.glob("*.json")):
            raw = json.loads(
                path.read_text(encoding="utf-8")
            )

            if raw["id"] in processed:
                stats["deja_traites"] += 1
                continue

            pending.append(normalize_article(raw))

        pending.sort(
            key=lambda article: (
                article["recupere_le"] or now,
                article["id"],
            )
        )

        for article in pending:
            if article["id"] in processed:
                stats["deja_traites"] += 1
                continue

            source = article["source"]

            stats["entrants"] += 1
            by_source[source]["entrants"] += 1

            rejection = evaluate_article(article, now)

            if rejection is not None:
                insert_rejection(
                    conn,
                    article,
                    rejection.rule,
                    rejection.reason,
                )

                stats["rejetes"] += 1
                by_rule[rejection.rule] += 1
                by_source[source]["rejetes"] += 1

                if len(top_rejets) < 5:
                    top_rejets.append({
                        "id": article["id"],
                        "source": article["source"],
                        "titre": article["titre"],
                        "lien": article["lien"],
                        "regle": rejection.rule,
                        "motif": rejection.reason,
                    })

                processed.add(article["id"])
                continue

            duplicate = find_duplicate(
                article,
                candidates,
            )

            if duplicate is not None:
                insert_rejection(
                    conn,
                    article,
                    duplicate.rule,
                    f"Similarité : {duplicate.similarity:.4f}",
                    duplicate.reference_id,
                )

                stats["rejetes"] += 1
                by_rule[duplicate.rule] += 1
                by_source[source]["rejetes"] += 1

                if len(top_rejets) < 5:
                    top_rejets.append({
                        "id": article["id"],
                        "source": article["source"],
                        "titre": article["titre"],
                        "lien": article["lien"],
                        "regle": duplicate.rule,
                        "motif": f"Similarité : {duplicate.similarity:.4f}",
                        "article_reference_id": duplicate.reference_id,
                    })

                processed.add(article["id"])
                continue

            insert_clean_article(conn, article)

            candidates.append(
                {
                    "id": article["id"],
                    "titre": article["titre"],
                }
            )

            processed.add(article["id"])
            stats["conserves"] += 1
            by_source[source]["conserves"] += 1

    stats["par_regle"] = dict(by_rule)

    stats["par_source"] = {
        source: {
            "entrants": counts["entrants"],
            "conserves": counts["conserves"],
            "rejetes": counts["rejetes"],
        }
        for source, counts in sorted(by_source.items())
    }

    stats["top_rejets"] = top_rejets

    write_reports(stats)
    print(json.dumps(stats, ensure_ascii=False, indent=2))

    return stats


if __name__ == "__main__":
    clean_all()
