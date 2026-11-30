import logging
import os
import time
from datetime import UTC, datetime

import feedparser
import requests

from gazette.database import (
    get_active_sources,
    mark_failure,
    mark_success,
)
from gazette.http_client import fetch_feed
from gazette.logging_config import get_logger, log_event
from gazette.storage import save_article

logger = get_logger()


def parse_feed(content, source):
    feed = feedparser.parse(content)

    if not feed.version or (feed.bozo and not feed.entries):
        raise ValueError("Flux RSS ou Atom invalide")

    articles = []

    for entry in feed.entries:
        published = (
            entry.get("published")
            or entry.get("updated")
        )

        article = {
            "id": None,
            "source": source,
            "lien": entry.get("link", "").strip(),
            "titre": entry.get("title", ""),
            "resume": entry.get("summary", ""),
            "publie_le": published,
            "recupere_le": datetime.now(UTC).isoformat(),
            "rubrique": [
                tag.get("term", "")
                for tag in entry.get("tags", [])
            ],
            "payload": {
                key: entry[key]
                for key in (
                    "id",
                    "link",
                    "title",
                    "summary",
                    "published",
                    "updated",
                    "tags",
                )
                if key in entry
            },
        }

        articles.append(article)

    return articles


def collect_source(source, output_dir="articles_bruts"):
    start = time.monotonic()

    counters = {
        "items_recus": 0,
        "items_ecrits": 0,
        "items_ignores": 0,
        "items_sans_lien": 0,
    }

    status = "success"
    error_message = None
    failures = 0
    active = True

    try:
        response = fetch_feed(
            source["url_flux"],
            etag=source["etag"],
            last_modified=source["last_modified"],
        )

        if response.status_code == 304:
            status = "not_modified"

            mark_success(
                source["id"],
                response.headers.get("ETag") or source["etag"],
                response.headers.get("Last-Modified")
                or source["last_modified"],
            )

        else:
            articles = parse_feed(
                response.content,
                source["nom"],
            )

            counters["items_recus"] = len(articles)

            for article in articles:
                if not article["lien"]:
                    counters["items_ignores"] += 1
                    counters["items_sans_lien"] += 1
                    continue

                if save_article(article, output_dir):
                    counters["items_ecrits"] += 1
                else:
                    counters["items_ignores"] += 1

            mark_success(
                source["id"],
                response.headers.get("ETag"),
                response.headers.get("Last-Modified"),
            )

    except (requests.RequestException, ValueError) as error:
        status = "failure"
        error_message = str(error)

        state = mark_failure(source["id"])
        failures = state["echecs_consecutifs"]
        active = state["actif"]

        if not active:
            status = "sleeping"

    result = {
        "source": source["nom"],
        "statut": status,
        **counters,
        "duree_secondes": round(
            time.monotonic() - start, 3
        ),
        "echecs_consecutifs": failures,
        "actif": active,
        "erreur": error_message,
    }

    log_event(
        logger,
        level=(
            logging.ERROR
            if status in ("failure", "sleeping")
            else logging.INFO
        ),
        **result,
    )

    return result


def collect_all():
    sources = get_active_sources()
    output_dir = os.getenv(
        "RAW_DATA_DIR",
        "articles_bruts",
    )

    results = []

    for source in sources:
        result = collect_source(source, output_dir)
        results.append(result)

    log_event(
        logger,
        evenement="bilan_collecte",
        sources_traitees=len(results),
        sources_en_echec=sum(
            result["statut"] in ("failure", "sleeping")
            for result in results
        ),
        articles_recus=sum(
            result["items_recus"] for result in results
        ),
        articles_ecrits=sum(
            result["items_ecrits"] for result in results
        ),
        articles_ignores=sum(
            result["items_ignores"] for result in results
        ),
    )

    return results


if __name__ == "__main__":
    collect_all()