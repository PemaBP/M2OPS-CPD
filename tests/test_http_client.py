from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest
import requests

from gazette.http_client import fetch_feed


class UnavailableHandler(BaseHTTPRequestHandler):
    attempts = 0

    def do_GET(self):
        type(self).attempts += 1
        self.send_response(503)
        self.end_headers()

    def log_message(self, format, *args):
        pass


def test_retry_on_503():
    UnavailableHandler.attempts = 0

    server = HTTPServer(
        ("127.0.0.1", 0),
        UnavailableHandler,
    )

    thread = Thread(
        target=server.serve_forever,
        daemon=True,
    )
    thread.start()

    try:
        port = server.server_address[1]
        url = f"http://127.0.0.1:{port}/rss"

        with pytest.raises(requests.HTTPError) as error:
            fetch_feed(
                url,
                max_attempts=3,
                backoff=0,
            )

        assert error.value.response.status_code == 503
        assert UnavailableHandler.attempts == 3

    finally:
        server.shutdown()
        server.server_close()
        thread.join()