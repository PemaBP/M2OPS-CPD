
import numpy as np
import pytest

from gazette.theme_naming import (
    build_theme_name,
    extract_keywords,
    name_themes,
)


def test_extract_keywords():
    documents = [
        "pandas pandas zoo beauval pandas",
        "rugby rugby tournoi stade rugby",
    ]

    keywords = extract_keywords(documents)

    assert len(keywords) == 2
    assert "pandas" in " ".join(keywords[0])
    assert "rugby" in " ".join(keywords[1])


def test_stop_words():
    keywords = extract_keywords(
        ["le zoo de beauval et les pandas"]
    )

    assert "le" not in keywords[0]
    assert "de" not in keywords[0]
    assert "les" not in keywords[0]


def test_empty_documents():
    assert extract_keywords([]) == []


def test_empty_vocabulary():
    assert extract_keywords(
        ["le la les", "de du des"]
    ) == [[], []]


def test_keyword_limit():
    keywords = extract_keywords(
        ["pandas zoo beauval chine animaux"],
        top_keywords=2,
    )

    assert len(keywords[0]) <= 2


def test_invalid_keyword_limit():
    with pytest.raises(ValueError):
        extract_keywords(
            ["pandas"],
            top_keywords=0,
        )


def test_build_theme_name():
    assert build_theme_name(
        ["pandas", "beauval"],
        label=0,
    ) == "Pandas — Beauval"


def test_name_without_keywords():
    assert build_theme_name([], 7) == "Theme 7"


def test_name_avoids_repetition():
    assert build_theme_name(
        ["pandas chinois", "pandas", "beauval"],
        label=0,
    ) == "Pandas chinois — Beauval"


def test_name_themes():
    articles = [
        {
            "id": "a",
            "source": "Source A",
            "titre": "Pandas chinois au zoo",
        },
        {
            "id": "b",
            "source": "Source B",
            "titre": "Pandas au zoo de Beauval",
        },
        {
            "id": "c",
            "source": "Source A",
            "titre": "Tournoi de rugby",
        },
    ]

    themes = name_themes(
        articles,
        np.array([0, 0, 1]),
    )

    assert len(themes) == 2
    assert themes[0]["taille"] == 2
    assert themes[0]["nombre_sources"] == 2
    assert themes[0]["article_ids"] == ["a", "b"]


def test_noise_is_excluded():
    articles = [
        {
            "id": "a",
            "source": "Source A",
            "titre": "Pandas au zoo",
        },
        {
            "id": "b",
            "source": "Source B",
            "titre": "Article isole",
        },
    ]

    themes = name_themes(
        articles,
        np.array([0, -1]),
    )

    assert len(themes) == 1
    assert themes[0]["article_ids"] == ["a"]


def test_all_noise():
    articles = [
        {
            "id": "a",
            "source": "Source A",
            "titre": "Article isole",
        },
    ]

    assert name_themes(
        articles,
        np.array([-1]),
    ) == []


def test_invalid_labels():
    with pytest.raises(ValueError):
        name_themes(
            [{"id": "a"}],
            np.array([0, 1]),
        )
