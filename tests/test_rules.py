
from datetime import UTC, datetime, timedelta

import pytest

from gazette.rules import evaluate_article

NOW = datetime(2026, 11, 30, 15, 0, tzinfo=UTC)


def make_article(title="Une actualité nationale"):
    return {
        "id": "test-001",
        "source": "Source test",
        "lien": "https://example.com/article",
        "titre": title,
        "resume": "Un résumé informatif.",
        "publie_le": NOW - timedelta(hours=2),
        "recupere_le": NOW,
        "rubrique": [],
    }


@pytest.mark.parametrize(
    ("title", "expected_rule"),
    [
        ("Contenu partenaire : découvrir une offre", "R01_publi"),
        ("Horoscope du lundi", "R02_horoscope"),
        ("Programme TV de ce soir", "R03_tv"),
        (
            "La Dépêche du Midi lance son espace jeux",
            "R04_jeux",
        ),
        ("Code promo : profitez de cette offre", "R10_commerce"),
        (
            "Approuvez-vous le projet d'alliance des droites ?",
            "R11_sondage",
        ),
    ],
)
def test_content_rules(title, expected_rule):
    result = evaluate_article(make_article(title), NOW)

    assert result is not None
    assert result.rule == expected_rule


def test_empty_title():
    result = evaluate_article(make_article("   "), NOW)

    assert result.rule == "R05_titre_vide"


def test_future_date():
    article = make_article()
    article["publie_le"] = NOW + timedelta(days=1)

    result = evaluate_article(article, NOW)

    assert result.rule == "R06_date_future"


def test_invalid_publication_date():
    article = make_article()
    article["publie_le"] = None

    result = evaluate_article(article, NOW)

    assert result.rule == "R07_date_invalide"


def test_invalid_retrieval_date():
    article = make_article()
    article["recupere_le"] = None

    result = evaluate_article(article, NOW)

    assert result.rule == "R07_date_invalide"


def test_valid_article():
    assert evaluate_article(make_article(), NOW) is None


def test_empty_summary_is_allowed():
    article = make_article()
    article["resume"] = ""

    assert evaluate_article(article, NOW) is None


def test_old_article_is_allowed():
    article = make_article()
    article["publie_le"] = NOW - timedelta(days=60)

    assert evaluate_article(article, NOW) is None


def test_news_about_advertising_is_allowed():
    article = make_article(
        "Le gouvernement veut réglementer la publicité"
    )

    assert evaluate_article(article, NOW) is None


def test_news_about_black_friday_is_allowed():
    article = make_article(
        "Black Friday : les conséquences économiques"
    )

    assert evaluate_article(article, NOW) is None


def test_rule_using_category():
    article = make_article()
    article["rubrique"] = ["Horoscope"]

    result = evaluate_article(article, NOW)

    assert result.rule == "R02_horoscope"


def test_rule_priority():
    article = make_article("")
    article["publie_le"] = None

    result = evaluate_article(article, NOW)

    assert result.rule == "R05_titre_vide"
