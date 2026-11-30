import os
import time

import requests

TRANSIENT_STATUS_CODES = {
    429, 500, 502, 503, 504
}


def fetch_feed(
    url,
    etag=None,
    last_modified=None,
    max_attempts=3,
    backoff=2,
):
    headers = {
        "User-Agent": os.getenv(
            "RSS_USER_AGENT",
            "M2OPS-CPD/0.1 (Projet universitaire de collecte RSS)",
        )
    }

    if etag:
        headers["If-None-Match"] = etag

    if last_modified:
        headers["If-Modified-Since"] = last_modified

    for attempt in range(max_attempts):
        try:
            response = requests.get(
                url,
                headers=headers,
                timeout=(5, 20),
            )

            if response.status_code == 304:
                return response

            response.raise_for_status()
            return response

        except requests.HTTPError as error:
            status = error.response.status_code

            if status not in TRANSIENT_STATUS_CODES:
                raise

            if attempt == max_attempts - 1:
                raise

        except (
            requests.ConnectionError,
            requests.Timeout,
        ):
            if attempt == max_attempts - 1:
                raise

        time.sleep(backoff * (2 ** attempt))

    raise RuntimeError("Collecte HTTP impossible")