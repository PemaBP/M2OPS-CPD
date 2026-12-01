
import numpy as np
import pytest

from gazette.embeddings import (
    build_article_text,
    compute_input_hash,
    get_embeddings,
    load_config,
    validate_vectors,
)


def test_build_article_text():
    article = {
        "titre": "Un titre",
        "resume": "Un resume",
    }

    assert build_article_text(article) == (
        "Un titre\nUn resume"
    )


def test_build_article_text_without_summary():
    article = {
        "titre": "Un titre",
        "resume": None,
    }

    assert build_article_text(article) == "Un titre"


def test_build_article_text_whitespace():
    article = {
        "titre": "  Un titre  ",
        "resume": "  Un resume  ",
    }

    assert build_article_text(article) == (
        "Un titre\nUn resume"
    )


def test_input_hash_is_deterministic():
    assert compute_input_hash("Article A") == (
        compute_input_hash("Article A")
    )


def test_input_hash_changes_with_text():
    assert compute_input_hash("Article A") != (
        compute_input_hash("Article B")
    )


def test_input_hash_changes_with_normalization():
    assert compute_input_hash("Article A", True) != (
        compute_input_hash("Article A", False)
    )


def test_input_hash_length():
    assert len(compute_input_hash("Article")) == 64


def test_validate_vectors():
    vectors = np.array(
        [
            [1.0, 0.0],
            [0.0, 1.0],
        ],
        dtype=np.float32,
    )

    result = validate_vectors(
        vectors,
        count=2,
        dimension=2,
    )

    assert result.shape == (2, 2)
    assert result.dtype == np.float32


def test_invalid_vector_dimension():
    with pytest.raises(ValueError):
        validate_vectors(
            np.ones((2, 3)),
            count=2,
            dimension=384,
        )


def test_invalid_vector_values():
    with pytest.raises(ValueError):
        validate_vectors(
            np.array([[np.nan, 0.0]]),
            count=1,
            dimension=2,
        )


def test_invalid_vector_norm():
    with pytest.raises(ValueError):
        validate_vectors(
            np.array([[2.0, 0.0]]),
            count=1,
            dimension=2,
        )


def test_empty_articles():
    settings = {
        "model": "test-model",
        "revision": "test-version",
        "dimension": 384,
    }

    vectors, stats = get_embeddings(
        [],
        settings,
    )

    assert vectors.shape == (0, 384)
    assert stats["nombre_articles"] == 0
    assert stats["cache_hits"] == 0
    assert stats["cache_misses"] == 0


def test_load_config(tmp_path):
    path = tmp_path / "clustering.yaml"

    path.write_text(
        "data:\n  window_hours: 24\n",
        encoding="utf-8",
    )

    config = load_config(path)

    assert config["data"]["window_hours"] == 24


def test_invalid_config(tmp_path):
    path = tmp_path / "clustering.yaml"
    path.write_text("", encoding="utf-8")

    with pytest.raises(TypeError):
        load_config(path)
