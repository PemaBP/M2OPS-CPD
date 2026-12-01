
import numpy as np


def compute_centroid(vectors):
    matrix = np.asarray(vectors, dtype=np.float64)

    if matrix.ndim != 2 or len(matrix) == 0:
        raise ValueError("Le cluster doit contenir des vecteurs")

    if not np.isfinite(matrix).all():
        raise ValueError("Les vecteurs doivent être finis")

    norms = np.linalg.norm(matrix, axis=1)

    if np.any(norms == 0):
        raise ValueError("Un vecteur ne peut pas être nul")

    normalized = matrix / norms[:, None]
    centroid = normalized.mean(axis=0)
    norm = np.linalg.norm(centroid)

    if norm <= 1e-12:
        raise ValueError("Le centroïde est nul")

    return centroid / norm


def compute_similarities(vectors, centroid):
    matrix = np.asarray(vectors, dtype=np.float64)
    center = np.asarray(centroid, dtype=np.float64)

    if matrix.ndim != 2 or center.ndim != 1:
        raise ValueError("Dimensions invalides")

    if matrix.shape[1] != center.shape[0]:
        raise ValueError("Dimensions incompatibles")

    if not np.isfinite(matrix).all() or not np.isfinite(center).all():
        raise ValueError("Les vecteurs doivent être finis")

    norms = np.linalg.norm(matrix, axis=1)
    center_norm = np.linalg.norm(center)

    if np.any(norms == 0) or center_norm == 0:
        raise ValueError("Un vecteur ne peut pas être nul")

    similarities = (
        matrix @ center
    ) / (norms * center_norm)

    return np.clip(similarities, -1.0, 1.0)


def select_representative_articles(
    articles,
    vectors,
    top_k=3,
):
    if top_k <= 0:
        raise ValueError("top_k doit être positif")

    if len(articles) != len(vectors):
        raise ValueError(
            "Le nombre d'articles et de vecteurs doit correspondre"
        )

    if not articles:
        return []

    centroid = compute_centroid(vectors)
    similarities = compute_similarities(
        vectors,
        centroid,
    )

    indices = sorted(
        range(len(articles)),
        key=lambda index: (
            -float(similarities[index]),
            str(articles[index]["id"]),
        ),
    )

    representatives = []

    for rank, index in enumerate(
        indices[:top_k],
        start=1,
    ):
        article = articles[index]

        representatives.append(
            {
                "rang": rank,
                "article_id": article["id"],
                "titre": article["titre"],
                "source": article.get("source", ""),
                "lien": article.get("lien", ""),
                "similarite": round(
                    float(similarities[index]),
                    6,
                ),
                "article_central": rank == 1,
            }
        )

    return representatives


def select_cluster_representatives(
    articles,
    vectors,
    labels,
    top_k=3,
):
    if top_k <= 0:
        raise ValueError("top_k doit être positif")

    if not len(articles) == len(vectors) == len(labels):
        raise ValueError(
            "Articles, vecteurs et labels incompatibles"
        )

    matrix = np.asarray(vectors)
    labels = np.asarray(labels)

    representatives = {}

    for label in sorted(set(labels.tolist())):
        if label < 0:
            continue

        indices = np.flatnonzero(labels == label)

        cluster_articles = [
            articles[index]
            for index in indices
        ]

        cluster_vectors = matrix[indices]

        representatives[int(label)] = (
            select_representative_articles(
                cluster_articles,
                cluster_vectors,
                top_k=top_k,
            )
        )

    return representatives
