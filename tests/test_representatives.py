
import numpy as np
import pytest

from gazette.representatives import (
    compute_centroid,
    compute_similarities,
    select_cluster_representatives,
    select_representative_articles,
)


@pytest.fixture
def articles():
    return [
        {
            "id": "a1",
            "titre": "Mondiaux de natation à Pékin",
            "source": "Franceinfo",
        },
        {
            "id": "a2",
            "titre": "Léon Marchand champion du monde",
            "source": "Le Monde",
        },
        {
            "id": "a3",
            "titre": "Les performances de Léon Marchand",
            "source": "Le Figaro",
        },
    ]


def test_compute_centroid():
    vectors = np.array([
        [1.0, 0.0],
        [0.0, 1.0],
    ])

    centroid = compute_centroid(vectors)

    expected = np.array([
        1 / np.sqrt(2),
        1 / np.sqrt(2),
    ])

    assert np.allclose(centroid, expected)


def test_centroid_is_normalized():
    vectors = np.array([
        [1.0, 0.0],
        [1.0, 1.0],
    ])

    centroid = compute_centroid(vectors)

    assert np.isclose(np.linalg.norm(centroid), 1.0)


def test_centroid_empty():
    with pytest.raises(ValueError):
        compute_centroid(np.empty((0, 2)))


def test_centroid_zero_vector():
    with pytest.raises(ValueError):
        compute_centroid([[0.0, 0.0]])


def test_centroid_non_finite():
    with pytest.raises(ValueError):
        compute_centroid([[np.nan, 1.0]])


def test_compute_similarities():
    vectors = np.array([
        [1.0, 0.0],
        [0.0, 1.0],
        [-1.0, 0.0],
    ])

    similarities = compute_similarities(
        vectors,
        [1.0, 0.0],
    )

    assert np.allclose(
        similarities,
        [1.0, 0.0, -1.0],
    )


def test_select_central_article(articles):
    vectors = np.array([
        [1.0, 1.0],
        [1.0, 0.0],
        [0.0, 1.0],
    ])

    result = select_representative_articles(
        articles,
        vectors,
    )

    assert result[0]["article_id"] == "a1"
    assert result[0]["article_central"] is True
    assert result[0]["rang"] == 1


def test_representatives_are_ranked(articles):
    vectors = np.array([
        [1.0, 1.0],
        [1.0, 0.0],
        [0.0, 1.0],
    ])

    result = select_representative_articles(
        articles,
        vectors,
    )

    scores = [
        article["similarite"]
        for article in result
    ]

    assert scores == sorted(scores, reverse=True)


def test_top_k(articles):
    vectors = np.array([
        [1.0, 1.0],
        [1.0, 0.0],
        [0.0, 1.0],
    ])

    result = select_representative_articles(
        articles,
        vectors,
        top_k=2,
    )

    assert len(result) == 2


def test_top_k_larger_than_cluster(articles):
    vectors = np.ones((3, 2))

    result = select_representative_articles(
        articles,
        vectors,
        top_k=10,
    )

    assert len(result) == 3


def test_empty_articles():
    result = select_representative_articles(
        [],
        np.empty((0, 2)),
    )

    assert result == []


def test_invalid_lengths(articles):
    with pytest.raises(ValueError):
        select_representative_articles(
            articles,
            np.ones((2, 2)),
        )


def test_invalid_top_k(articles):
    with pytest.raises(ValueError):
        select_representative_articles(
            articles,
            np.ones((3, 2)),
            top_k=0,
        )


def test_deterministic_tie_breaking(articles):
    vectors = np.ones((3, 2))

    result = select_representative_articles(
        articles,
        vectors,
    )

    assert [
        article["article_id"]
        for article in result
    ] == ["a1", "a2", "a3"]


def test_cluster_representatives(articles):
    vectors = np.array([
        [1.0, 0.0],
        [1.0, 0.1],
        [0.0, 1.0],
    ])

    result = select_cluster_representatives(
        articles,
        vectors,
        [0, 0, 1],
    )

    assert set(result) == {0, 1}
    assert len(result[0]) == 2
    assert len(result[1]) == 1


def test_noise_is_excluded(articles):
    vectors = np.ones((3, 2))

    result = select_cluster_representatives(
        articles,
        vectors,
        [0, 0, -1],
    )

    assert -1 not in result
    assert len(result[0]) == 2


def test_all_noise(articles):
    result = select_cluster_representatives(
        articles,
        np.ones((3, 2)),
        [-1, -1, -1],
    )

    assert result == {}
