
import numpy as np
import pytest

from gazette.naming_pipeline import name_clusters


@pytest.fixture
def articles():
    return [
        {
            "id": "a",
            "titre": "Victoire de la France au rugby",
            "resume": "La France remporte le match.",
            "source": "Source A",
            "lien": "https://example.com/a",
        },
        {
            "id": "b",
            "titre": "Rugby : la France remporte le match",
            "resume": "Une victoire importante.",
            "source": "Source B",
            "lien": "https://example.com/b",
        },
        {
            "id": "c",
            "titre": "Resultats du match de rugby",
            "resume": "Victoire francaise.",
            "source": "Source C",
            "lien": "https://example.com/c",
        },
    ]


@pytest.fixture
def vectors():
    return np.array(
        [
            [1.0, 0.1],
            [0.9, 0.2],
            [0.8, 0.3],
        ],
        dtype=np.float32,
    )


@pytest.fixture
def config():
    return {
        "strategy": "generative",
        "top_keywords": 5,
        "top_representatives": 10,
        "model": "qwen2.5:3b",
        "model_digest": "test-digest",
    }


def mock_available(monkeypatch):
    monkeypatch.setattr(
        "gazette.naming_pipeline.resolve_naming_model",
        lambda config: {
            "modele": config["model"],
            "digest": config["model_digest"],
            "disponible": True,
        },
    )


def test_generative_naming(
    articles,
    vectors,
    config,
    monkeypatch,
):
    mock_available(monkeypatch)

    def fake_generate(
        representatives,
        keywords,
        model,
        cluster_size,
    ):
        assert len(representatives) == 3
        assert representatives[0]["resume"]
        assert keywords
        assert cluster_size == 3
        assert model == "qwen2.5:3b"

        return {
            "nom": "Victoire de la France au rugby",
            "methode": "generative",
            "fallback": False,
        }

    monkeypatch.setattr(
        "gazette.naming_pipeline.generate_theme_name",
        fake_generate,
    )

    themes, metrics = name_clusters(
        articles,
        vectors,
        np.array([0, 0, 0]),
        config,
    )

    assert len(themes) == 1
    assert themes[0]["nom"] == (
        "Victoire de la France au rugby"
    )
    assert themes[0]["nom_tfidf"]
    assert themes[0]["mots_cles"]
    assert len(themes[0]["representants"]) == 3
    assert metrics["nombre_generations"] == 1
    assert metrics["nombre_fallbacks"] == 0


def test_model_unavailable(
    articles,
    vectors,
    config,
    monkeypatch,
):
    monkeypatch.setattr(
        "gazette.naming_pipeline.resolve_naming_model",
        lambda config: {
            "modele": config["model"],
            "digest": None,
            "disponible": False,
        },
    )

    def unexpected_call(*args, **kwargs):
        pytest.fail("Ollama ne doit pas etre appele")

    monkeypatch.setattr(
        "gazette.naming_pipeline.generate_theme_name",
        unexpected_call,
    )

    themes, metrics = name_clusters(
        articles,
        vectors,
        np.array([0, 0, 0]),
        config,
    )

    assert themes[0]["nom"] == themes[0]["nom_tfidf"]
    assert themes[0]["nommage"]["fallback"]
    assert metrics["nombre_fallbacks"] == 1
    assert metrics["nombre_generations"] == 0


def test_extractive_fallback(
    articles,
    vectors,
    config,
    monkeypatch,
):
    mock_available(monkeypatch)

    monkeypatch.setattr(
        "gazette.naming_pipeline.generate_theme_name",
        lambda *args, **kwargs: {
            "nom": "Titre extractif de secours",
            "methode": "extractive",
            "fallback": True,
        },
    )

    themes, metrics = name_clusters(
        articles,
        vectors,
        np.array([0, 0, 0]),
        config,
    )

    assert themes[0]["nom"] == (
        "Titre extractif de secours"
    )
    assert metrics["nombre_fallbacks"] == 1


def test_tfidf_strategy(
    articles,
    vectors,
    config,
):
    config["strategy"] = "tfidf"

    themes, metrics = name_clusters(
        articles,
        vectors,
        np.array([0, 0, 0]),
        config,
    )

    assert len(themes) == 1
    assert metrics["strategie"] == "tfidf"
    assert metrics["nombre_generations"] == 0


def test_noise_only(
    articles,
    vectors,
    config,
):
    themes, metrics = name_clusters(
        articles,
        vectors,
        np.array([-1, -1, -1]),
        config,
    )

    assert themes == []
    assert metrics["nombre_themes"] == 0


def test_invalid_strategy(
    articles,
    vectors,
    config,
):
    config["strategy"] = "unknown"

    with pytest.raises(ValueError):
        name_clusters(
            articles,
            vectors,
            np.array([0, 0, 0]),
            config,
        )
