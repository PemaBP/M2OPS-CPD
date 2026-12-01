
import os
import time

import requests

from gazette.generative_naming import generate_theme_name
from gazette.representatives import select_cluster_representatives
from gazette.theme_naming import name_themes


def resolve_naming_model(config):
    base_url = os.getenv(
        "OLLAMA_URL",
        "http://127.0.0.1:11434",
    )

    model = config["model"]

    try:
        response = requests.get(
            f"{base_url.rstrip('/')}/api/tags",
            timeout=(5, 10),
        )

        response.raise_for_status()

        for item in response.json()["models"]:
            if item["name"] == model:
                digest = item["digest"]

                return {
                    "modele": model,
                    "digest": digest,
                    "disponible": (
                        digest == config["model_digest"]
                    ),
                }

    except (
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError,
    ):
        pass

    return {
        "modele": model,
        "digest": None,
        "disponible": False,
    }


def name_clusters(
    articles,
    vectors,
    labels,
    config,
):
    started = time.perf_counter()

    themes = name_themes(
        articles,
        labels,
        top_keywords=config["top_keywords"],
    )

    strategy = config.get("strategy", "tfidf")

    if strategy not in {"tfidf", "generative"}:
        raise ValueError("Strategie de nommage inconnue")

    if strategy == "tfidf" or not themes:
        return themes, {
            "strategie": strategy,
            "nombre_themes": len(themes),
            "nombre_generations": 0,
            "nombre_fallbacks": 0,
            "duree_secondes": round(
                time.perf_counter() - started, 4
            ),
        }

    model_info = resolve_naming_model(config)

    representatives = select_cluster_representatives(
        articles,
        vectors,
        labels,
        top_k=config["top_representatives"],
    )

    articles_by_id = {
        article["id"]: article
        for article in articles
    }

    generations = 0
    fallbacks = 0

    for theme in themes:
        selected = representatives[theme["label"]]

        enriched = [
            {
                **representative,
                "resume": (
                    articles_by_id[
                        representative["article_id"]
                    ].get("resume") or ""
                ),
            }
            for representative in selected
        ]

        theme["nom_tfidf"] = theme["nom"]
        theme["representants"] = enriched

        if model_info["disponible"]:
            generated = generate_theme_name(
                enriched,
                keywords=theme["mots_cles"],
                model=config["model"],
                cluster_size=theme["taille"],
            )
        else:
            generated = {
                "nom": theme["nom_tfidf"],
                "methode": "tfidf",
                "modele": config["model"],
                "fallback": True,
                "erreur": "Modele indisponible ou digest different",
            }

        theme["nom"] = generated["nom"]

        theme["nommage"] = {
            **generated,
            "digest_modele": model_info["digest"],
        }

        if generated["fallback"]:
            fallbacks += 1
        else:
            generations += 1

    metrics = {
        "strategie": strategy,
        "modele": config["model"],
        "digest_modele": model_info["digest"],
        "modele_disponible": model_info["disponible"],
        "nombre_themes": len(themes),
        "nombre_generations": generations,
        "nombre_fallbacks": fallbacks,
        "duree_secondes": round(
            time.perf_counter() - started, 4
        ),
    }

    return themes, metrics
