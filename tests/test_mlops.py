
import json

import numpy as np
import pytest

from gazette.mlops import (
    build_assignments,
    compute_corpus_hash,
    write_artifacts,
)


@pytest.fixture
def articles():
    return [
        {
            "id": "article-a",
            "titre": "Deux pandas au zoo",
            "resume": "Arrivee en janvier",
        },
        {
            "id": "article-b",
            "titre": "Tournoi de rugby",
            "resume": "Victoire de la France",
        },
    ]


def test_corpus_hash_deterministic(articles):
    assert (
        compute_corpus_hash(articles)
        == compute_corpus_hash(articles)
    )


def test_corpus_hash_length(articles):
    assert len(compute_corpus_hash(articles)) == 64


def test_corpus_hash_order_independent(articles):
    assert (
        compute_corpus_hash(articles)
        == compute_corpus_hash(articles[::-1])
    )


def test_corpus_hash_changes_with_title(articles):
    modified = [
        dict(article)
        for article in articles
    ]

    modified[0]["titre"] = "Nouveau titre"

    assert (
        compute_corpus_hash(articles)
        != compute_corpus_hash(modified)
    )


def test_corpus_hash_changes_with_summary(articles):
    modified = [
        dict(article)
        for article in articles
    ]

    modified[0]["resume"] = "Nouveau resume"

    assert (
        compute_corpus_hash(articles)
        != compute_corpus_hash(modified)
    )


def test_corpus_hash_changes_with_articles(articles):
    assert (
        compute_corpus_hash(articles)
        != compute_corpus_hash(articles[:1])
    )


def test_build_assignments(articles):
    assignments = build_assignments(
        articles,
        np.array([0, 1]),
    )

    assert assignments == [
        {
            "article_id": "article-a",
            "label": 0,
        },
        {
            "article_id": "article-b",
            "label": 1,
        },
    ]


def test_noise_assignment(articles):
    assignments = build_assignments(
        articles,
        np.array([0, -1]),
    )

    assert assignments[1]["label"] == -1


def test_invalid_assignments(articles):
    with pytest.raises(ValueError):
        build_assignments(
            articles,
            np.array([0]),
        )


def test_empty_assignments():
    assert build_assignments([], []) == []


def test_write_artifacts(tmp_path):
    metadata = {
        "run_id": "test-run",
        "nombre_articles": 1,
    }

    themes = [
        {
            "label": 0,
            "nom": "Pandas",
            "taille": 1,
        }
    ]

    assignments = [
        {
            "article_id": "article-a",
            "label": 0,
        }
    ]

    paths = write_artifacts(
        "test-run",
        metadata,
        themes,
        assignments,
        artifact_dir=tmp_path,
    )

    assert set(paths) == {
        "metadata",
        "themes",
        "assignments",
    }

    directory = tmp_path / "test-run"

    assert json.loads(
        (directory / "metadata.json").read_text()
    ) == metadata

    assert json.loads(
        (directory / "themes.json").read_text()
    ) == themes

    assert json.loads(
        (directory / "assignments.json").read_text()
    ) == assignments


def test_artifacts_not_overwritten(tmp_path):
    write_artifacts(
        "test-run",
        {},
        [],
        [],
        artifact_dir=tmp_path,
    )

    with pytest.raises(FileExistsError):
        write_artifacts(
            "test-run",
            {},
            [],
            [],
            artifact_dir=tmp_path,
        )
