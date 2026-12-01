
from collections import Counter

import numpy as np
from sklearn.cluster import (
    HDBSCAN,
    AgglomerativeClustering,
    KMeans,
)
from sklearn.metrics import silhouette_score


def cluster_embeddings(
    vectors: np.ndarray,
    settings: dict,
) -> np.ndarray:
    if vectors.ndim != 2:
        raise ValueError("Matrice de vecteurs invalide")

    if not np.isfinite(vectors).all():
        raise ValueError("Vecteurs invalides")

    count = len(vectors)

    if count == 0:
        return np.empty(0, dtype=int)

    if count == 1:
        return np.array([-1], dtype=int)

    algorithm = settings["algorithm"]

    if algorithm == "kmeans":
        model = KMeans(
            n_clusters=min(
                int(settings.get("n_clusters", 15)),
                count,
            ),
            random_state=int(
                settings.get("random_state", 42)
            ),
            n_init=10,
        )

    elif algorithm == "hdbscan":
        min_cluster_size = int(
            settings.get("min_cluster_size", 5)
        )

        if count < min_cluster_size:
            return np.full(count, -1, dtype=int)

        model = HDBSCAN(
            min_cluster_size=min_cluster_size,
            min_samples=int(
                settings.get("min_samples", 3)
            ),
            metric=settings.get("metric", "euclidean"),
            copy=True,
        )

    elif algorithm == "agglomerative":
        model = AgglomerativeClustering(
            n_clusters=min(
                int(settings.get("n_clusters", 15)),
                count,
            ),
            metric=settings.get("metric", "cosine"),
            linkage=settings.get("linkage", "average"),
        )

    else:
        raise ValueError(
            f"Algorithme inconnu : {algorithm}"
        )

    return model.fit_predict(vectors)


def compute_cluster_metrics(
    vectors: np.ndarray,
    labels: np.ndarray,
) -> dict:
    if len(vectors) != len(labels):
        raise ValueError(
            "Nombre de labels incompatible"
        )

    count = len(labels)

    sizes = Counter(
        int(label)
        for label in labels
        if label >= 0
    )

    noise_count = int(np.sum(labels == -1))

    assigned_count = count - noise_count

    mask = labels >= 0

    silhouette = None

    if 2 <= len(sizes) < assigned_count:
        silhouette = round(
            float(
                silhouette_score(
                    vectors[mask],
                    labels[mask],
                    metric="cosine",
                )
            ),
            4,
        )

    return {
        "nombre_articles": count,
        "nombre_themes": len(sizes),
        "articles_affectes": assigned_count,
        "articles_bruit": noise_count,
        "taux_bruit": round(
            noise_count / count * 100,
            2,
        ) if count else 0.0,
        "taille_mediane": float(
            np.median(list(sizes.values()))
        ) if sizes else 0.0,
        "taille_min": min(
            sizes.values(),
            default=0,
        ),
        "taille_max": max(
            sizes.values(),
            default=0,
        ),
        "part_theme_max": round(
            max(sizes.values(), default=0)
            / count * 100,
            2,
        ) if count else 0.0,
        "silhouette": silhouette,
    }
