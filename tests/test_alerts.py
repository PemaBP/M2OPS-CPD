
from unittest.mock import patch

import pytest
import requests

from gazette.alerts import build_alert_message, send_alert

TEST_WEBHOOK = "https://example.com/webhook"


def make_failure():
    return {
        "statut": "ECHEC",
        "date_controle": "2026-12-01T09:00:00+00:00",
        "nombre_violations": 1,
        "violations": [
            {
                "controle": "Q03_taux_rejet",
                "source": "Le Bien Public",
                "message": "Le Bien Public : taux de rejet de 95 %",
                "valeur": 95.0,
                "seuil": 80.0,
            },
        ],
    }


def test_build_alert_message():
    message = build_alert_message(make_failure())

    assert "M2OPS-CPD" in message
    assert "ECHEC" in message
    assert "Q03_taux_rejet" in message
    assert "Le Bien Public" in message
    assert "95" in message
    assert "80" in message


def test_no_alert_when_quality_ok():
    with patch("gazette.alerts.requests.post") as post:
        result = send_alert({"statut": "OK"})

        assert result is False
        post.assert_not_called()


def test_send_alert():
    with patch("gazette.alerts.requests.post") as post:
        post.return_value.status_code = 204

        result = send_alert(
            make_failure(),
            webhook_url=TEST_WEBHOOK,
        )

        assert result is True
        post.assert_called_once()

        payload = post.call_args.kwargs["json"]

        assert "Q03_taux_rejet" in payload["content"]
        assert payload["allowed_mentions"] == {"parse": []}


def test_missing_webhook(monkeypatch):
    monkeypatch.delenv(
        "DISCORD_WEBHOOK_URL",
        raising=False,
    )

    with pytest.raises(RuntimeError, match="DISCORD_WEBHOOK_URL"):
        send_alert(make_failure())


def test_discord_http_error():
    with patch("gazette.alerts.requests.post") as post:
        post.return_value.raise_for_status.side_effect = (
            requests.HTTPError("HTTP 400")
        )

        with pytest.raises(RuntimeError, match="Discord"):
            send_alert(
                make_failure(),
                webhook_url=TEST_WEBHOOK,
            )


def test_discord_timeout():
    with patch("gazette.alerts.requests.post") as post:
        post.side_effect = requests.Timeout()

        with pytest.raises(RuntimeError, match="Discord"):
            send_alert(
                make_failure(),
                webhook_url=TEST_WEBHOOK,
            )
