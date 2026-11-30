
from copy import deepcopy
from datetime import UTC, datetime

from gazette.normalization import (
    fix_encoding,
    normalize_article,
    normalize_date,
    normalize_summary,
    normalize_text,
    normalize_title,
)


def test_remove_html():
    assert normalize_text("<p>Bonjour <b>Paris</b></p>") == (
        "Bonjour Paris"
    )


def test_decode_html_entities():
    assert normalize_text("France &amp; Europe") == "France & Europe"


def test_normalize_whitespace():
    assert normalize_text("  Bonjour \n\t Paris  ") == "Bonjour Paris"


def test_fix_encoding():
    assert fix_encoding("ActualitÃ©") == "Actualité"


def test_remove_scripts():
    assert normalize_text("<script>alert(1)</script>Bonjour") == "Bonjour"


def test_empty_text():
    assert normalize_text(None) == ""
    assert normalize_text("") == ""


def test_normalize_title():
    assert normalize_title("ÉLECTIONS : les résultats !") == (
        "élections les résultats"
    )


def test_summary_length():
    assert len(normalize_summary("a" * 800)) == 500


def test_date_conversion_to_utc():
    result = normalize_date("Mon, 30 Nov 2026 15:30:00 +0100")

    assert result == datetime(2026, 11, 30, 14, 30, tzinfo=UTC)


def test_invalid_date():
    assert normalize_date("date invalide") is None


def test_missing_date():
    assert normalize_date(None) is None


def test_date_without_timezone():
    assert normalize_date("2026-11-30 15:30:00") is None


def test_normalize_article_without_mutation():
    raw = {
        "id": "article-001",
        "source": "Franceinfo",
        "lien": "https://example.com/article",
        "titre": "<b>Actualité</b>",
        "resume": "<p>Un résumé.</p>",
        "publie_le": "Mon, 30 Nov 2026 15:30:00 +0100",
        "recupere_le": "2026-11-30T15:00:00+00:00",
        "rubrique": [" Actualités "],
    }

    original = deepcopy(raw)
    clean = normalize_article(raw)

    assert clean["id"] == raw["id"]
    assert clean["source"] == raw["source"]
    assert clean["titre"] == "Actualité"
    assert clean["titre_normalise"] == "actualité"
    assert clean["resume"] == "Un résumé."
    assert clean["rubrique"] == ["Actualités"]
    assert raw == original
