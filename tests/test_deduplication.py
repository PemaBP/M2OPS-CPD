
import pytest

from gazette.deduplication import (
    find_duplicate,
    jaccard_similarity,
    tokenize,
)


def make_article(article_id, title):
    return {
        "id": article_id,
        "titre": title,
    }


def test_tokenize():
    assert tokenize("Bonjour, Paris ! Bonjour") == {
        "bonjour",
        "paris",
    }


def test_jaccard_identical():
    assert jaccard_similarity("Bonjour Paris", "Bonjour Paris") == 1.0


def test_jaccard_different():
    assert jaccard_similarity("Bonjour Paris", "Bonsoir Lyon") == 0.0


def test_jaccard_partial():
    assert jaccard_similarity(
        "France Europe",
        "France Monde",
    ) == pytest.approx(1 / 3)


def test_jaccard_empty():
    assert jaccard_similarity("", "") == 0.0


def test_exact_duplicate():
    article = make_article("a2", "Les résultats des élections")
    reference = make_article("a1", "LES RÉSULTATS DES ÉLECTIONS !")

    result = find_duplicate(article, [reference])

    assert result is not None
    assert result.rule == "R08_doublon_exact"
    assert result.reference_id == "a1"
    assert result.similarity == 1.0


def test_approximate_duplicate():
    article = make_article(
        "a2",
        "Le gouvernement annonce une nouvelle réforme fiscale",
    )

    reference = make_article(
        "a1",
        "Le gouvernement annonce une nouvelle réforme",
    )

    result = find_duplicate(article, [reference])

    assert result is not None
    assert result.rule == "R09_doublon_proche"
    assert result.reference_id == "a1"
    assert result.similarity == pytest.approx(6 / 7)


def test_distinct_articles():
    article = make_article("a2", "Les résultats des élections")
    reference = make_article("a1", "La météo du week-end")

    assert find_duplicate(article, [reference]) is None


def test_same_article_is_ignored():
    article = make_article("a1", "Une actualité nationale")

    assert find_duplicate(article, [article]) is None


def test_short_titles_are_not_approximate_duplicates():
    article = make_article("a2", "France Europe Monde")
    reference = make_article("a1", "France Europe")

    assert find_duplicate(
        article,
        [reference],
        threshold=0.5,
    ) is None


def test_exact_duplicate_has_priority():
    article = make_article(
        "a3",
        "Le gouvernement annonce une nouvelle réforme fiscale",
    )

    approximate = make_article(
        "a1",
        "Le gouvernement annonce une nouvelle réforme",
    )

    exact = make_article("a2", article["titre"])

    result = find_duplicate(article, [approximate, exact])

    assert result.rule == "R08_doublon_exact"
    assert result.reference_id == "a2"


def test_no_candidates():
    article = make_article("a1", "Une actualité nationale")

    assert find_duplicate(article, []) is None


def test_invalid_threshold():
    article = make_article("a1", "Une actualité nationale")

    with pytest.raises(ValueError):
        find_duplicate(article, [], threshold=1.5)


def test_real_duplicate_from_td3():
    article = make_article(
        "dna-001",
        "Consommation. Fruits et légumes, viande… voici les prix "
        "qui augmenteront le plus en 2027, et pourquoi",
    )

    reference = make_article(
        "dauphine-001",
        "Consommation. Fruits et légumes, viande… voici les prix "
        "qui augmenteront le plus en 2027 (et pourquoi)",
    )

    result = find_duplicate(article, [reference])

    assert result is not None
    assert result.rule == "R08_doublon_exact"
    

def test_different_numbers_are_not_duplicates():
    article = {
        "id": "article-a",
        "titre": (
            "Le gouvernement annonce une hausse "
            "des pensions de 5 %"
        ),
    }

    candidates = [
        {
            "id": "article-b",
            "titre": (
                "Le gouvernement annonce une hausse "
                "des pensions de 10 %"
            ),
        },
    ]

    assert find_duplicate(article, candidates) is None


def test_different_negations_are_not_duplicates():
    article = {
        "id": "article-a",
        "titre": (
            "Le gouvernement confirme la fermeture "
            "de cette usine en décembre"
        ),
    }

    candidates = [
        {
            "id": "article-b",
            "titre": (
                "Le gouvernement ne confirme pas la fermeture "
                "de cette usine en décembre"
            ),
        },
    ]

    assert find_duplicate(article, candidates) is None


def test_same_numbers_allow_duplicates():
    article = {
        "id": "article-a",
        "titre": (
            "Le gouvernement annonce une hausse "
            "des pensions de 5 %"
        ),
    }

    candidates = [
        {
            "id": "article-b",
            "titre": (
                "Le gouvernement annonce une hausse "
                "des pensions de 5 % demain"
            ),
        },
    ]

    result = find_duplicate(article, candidates)

    assert result is not None
    assert result.rule == "R09_doublon_proche"


def test_same_negations_allow_duplicates():
    article = {
        "id": "article-a",
        "titre": (
            "Le gouvernement ne confirme pas la fermeture "
            "de cette usine en décembre"
        ),
    }

    candidates = [
        {
            "id": "article-b",
            "titre": (
                "Le gouvernement ne confirme pas la fermeture "
                "de cette usine en décembre prochain"
            ),
        },
    ]

    result = find_duplicate(article, candidates)

    assert result is not None
    assert result.rule == "R09_doublon_proche"


def test_different_decimal_numbers_are_not_duplicates():
    article = {
        "id": "article-a",
        "titre": (
            "Le gouvernement annonce une hausse "
            "des pensions de 2,5 %"
        ),
    }

    candidates = [
        {
            "id": "article-b",
            "titre": (
                "Le gouvernement annonce une hausse "
                "des pensions de 3,5 %"
            ),
        },
    ]

    assert find_duplicate(article, candidates) is None


def test_exact_duplicate_remains_valid():
    article = {
        "id": "article-a",
        "titre": "Le gouvernement annonce une hausse de 5 %",
    }

    candidates = [
        {
            "id": "article-b",
            "titre": "Le gouvernement annonce une hausse de 5 %",
        },
    ]

    result = find_duplicate(article, candidates)

    assert result is not None
    assert result.rule == "R08_doublon_exact"

