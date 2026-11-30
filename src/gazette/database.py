import csv
import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row


def get_connection():
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "La variable DATABASE_URL est obligatoire"
        )

    return psycopg.connect(
        database_url,
        row_factory=dict_row,
    )


def import_sources(csv_path="sources.csv"):
    path = Path(csv_path)

    with path.open(encoding="utf-8-sig", newline="") as file:
        sources = list(csv.DictReader(file))

    with get_connection() as conn, conn.cursor() as cur:
        for source in sources:
            url = source["acces"].strip() or None

            cur.execute(
                """
                    INSERT INTO sources (
                        nom, type, region, url_flux, actif
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (nom) DO UPDATE SET
                        type = EXCLUDED.type,
                        region = EXCLUDED.region,
                        actif = CASE
                            WHEN sources.url_flux IS DISTINCT
                                FROM EXCLUDED.url_flux
                            THEN EXCLUDED.actif
                            ELSE sources.actif
                        END,
                        echecs_consecutifs = CASE
                            WHEN sources.url_flux IS DISTINCT
                                FROM EXCLUDED.url_flux
                            THEN 0
                            ELSE sources.echecs_consecutifs
                        END,
                        etag = CASE
                            WHEN sources.url_flux IS DISTINCT
                                FROM EXCLUDED.url_flux
                            THEN NULL
                            ELSE sources.etag
                        END,
                        last_modified = CASE
                            WHEN sources.url_flux IS DISTINCT
                                FROM EXCLUDED.url_flux
                            THEN NULL
                            ELSE sources.last_modified
                        END,
                        derniere_reussite = CASE
                            WHEN sources.url_flux IS DISTINCT
                                FROM EXCLUDED.url_flux
                            THEN NULL
                            ELSE sources.derniere_reussite
                        END,
                        url_flux = EXCLUDED.url_flux
                    """,
                (
                    source["nom"],
                    source["type"],
                    source["region"],
                    url,
                    bool(url),
                ),
            )

    return len(sources)


def get_active_sources():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
                SELECT *
                FROM sources
                WHERE actif = TRUE
                ORDER BY id
                """
        )
        return cur.fetchall()


def mark_success(source_id, etag=None, last_modified=None):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
                UPDATE sources
                SET derniere_reussite = NOW(),
                    echecs_consecutifs = 0,
                    etag = %s,
                    last_modified = %s
                WHERE id = %s
                """,
            (etag, last_modified, source_id),
        )


def mark_failure(source_id):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
                UPDATE sources
                SET echecs_consecutifs =
                        echecs_consecutifs + 1,
                    actif = CASE
                        WHEN echecs_consecutifs + 1 >= 3
                        THEN FALSE
                        ELSE actif
                    END
                WHERE id = %s
                RETURNING echecs_consecutifs, actif
                """,
            (source_id,),
        )
        return cur.fetchone()