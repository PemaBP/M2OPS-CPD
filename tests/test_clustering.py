
import numpy as np
import pytest

from gazette.clustering import (
    cluster_embeddings,
    compute_cluster_metrics,
)


@pytest.fixture
def sample_vectors():
    rng = np.random.default_rng(42)

    group_a = rng.normal(
        loc=[1, 0],
        scale=0.03,
        size=(10, 2),
    )

    group_b = rng.normal(
        loc=[0, 1],
        scale=0.03,
        size=(10, 2),
    )

    return np.vstack([group_a, group_b])


def test_kmeans(sample_vectors):
    labels = cluster_embeddings(
        sample_vectors,
        {
            "algorithm": "kmeans",
            "n_clusters": 2,
        },
    )

    assert len(labels) == 20
    assert len(set(labels)) == 2


def test_hdbscan(sample_vectors):
    labels = cluster_embeddings(
        sample_vectors,
        {
            "algorithm": "hdbscan",
            "min_cluster_size": 5,
            "min_samples": 3,
        },
    )

    assert len(labels) == 20
    assert len(set(labels) - {-1}) >= 2


def test_agglomerative(sample_vectors):
    labels = cluster_embeddings(
        sample_vectors,
        {
            "algorithm": "agglomerative",
            "n_clusters": 2,
        },
    )

    assert len(labels) == 20
    assert len(set(labels)) == 2


def test_empty_vectors():
    labels = cluster_embeddings(
        np.empty((0, 384)),
        {"algorithm": "hdbscan"},
    )

    assert len(labels) == 0


def test_single_article():
    labels = cluster_embeddings(
        np.ones((1, 384)),
        {"algorithm": "hdbscan"},
    )

    assert labels.tolist() == [-1]


def test_insufficient_articles():
    labels = cluster_embeddings(
        np.ones((3, 384)),
        {
            "algorithm": "hdbscan",
            "min_cluster_size": 5,
        },
    )

    assert labels.tolist() == [-1, -1, -1]


def test_unknown_algorithm(sample_vectors):
    with pytest.raises(ValueError):
        cluster_embeddings(
            sample_vectors,
            {"algorithm": "unknown"},
        )


def test_cluster_metrics(sample_vectors):
    labels = np.array([0] * 10 + [1] * 10)

    metrics = compute_cluster_metrics(
        sample_vectors,
        labels,
    )

    assert metrics["nombre_articles"] == 20
    assert metrics["nombre_themes"] == 2
    assert metrics["articles_bruit"] == 0
    assert metrics["taille_mediane"] == 10
    assert metrics["part_theme_max"] == 50
    assert metrics["silhouette"] > 0.8


def test_noise_metrics(sample_vectors):
    labels = np.array(
        [0] * 8 + [1] * 8 + [-1] * 4
    )

    metrics = compute_cluster_metrics(
        sample_vectors,
        labels,
    )

    assert metrics["articles_bruit"] == 4
    assert metrics["taux_bruit"] == 20
    assert metrics["articles_affectes"] == 16


def test_all_noise(sample_vectors):
    labels = np.full(20, -1)

    metrics = compute_cluster_metrics(
        sample_vectors,
        labels,
    )

    assert metrics["nombre_themes"] == 0
    assert metrics["taux_bruit"] == 100
    assert metrics["silhouette"] is None


def test_single_cluster(sample_vectors):
    labels = np.zeros(20, dtype=int)

    metrics = compute_cluster_metrics(
        sample_vectors,
        labels,
    )

    assert metrics["nombre_themes"] == 1
    assert metrics["part_theme_max"] == 100
    assert metrics["silhouette"] is None


def test_empty_metrics():
    metrics = compute_cluster_metrics(
        np.empty((0, 384)),
        np.empty(0, dtype=int),
    )

    assert metrics["nombre_articles"] == 0
    assert metrics["nombre_themes"] == 0
    assert metrics["silhouette"] is None


def test_invalid_labels(sample_vectors):
    with pytest.raises(ValueError):
        compute_cluster_metrics(
            sample_vectors,
            np.array([0, 1]),
        )
