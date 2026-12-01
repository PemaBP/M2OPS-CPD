
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

STOP_WORDS = sorted(
    {"a", "au", "aux", "avec", "ce", "ces", "cet", "cette", "ceux", "comme", "dans", "de", "des", "du", "elle", "elles", "en", "entre", "est", "et", "eux", "il", "ils", "je", "la", "le", "les", "leur", "leurs", "lui", "ma", "mais", "me", "mes", "moi", "mon", "ne", "nos", "notre", "nous", "on", "ou", "par", "pas", "pour", "qu", "que", "quel", "quelle", "quelles", "quels", "qui", "sa", "sans", "se", "ses", "si", "son", "sont", "sous", "sur", "ta", "te", "tes", "toi", "ton", "tous", "tout", "toute", "toutes", "tu", "un", "une", "vos", "votre", "vous", "y", "à", "ça", "dès", "où", "très", "plus", "moins", "aussi", "après", "avant", "depuis", "pendant", "encore", "être", "avoir", "fait", "faire", "été", "sera", "c", "d", "j", "l", "m", "n", "s", "t", "direct", "video", "vidéo", "images", "reportage", "entretien", "décryptage", "récit", "explique", "découvrez", "pourquoi", "comment", "voici", "aujourd", "hui", "hier", "demain"}
)


def extract_keywords(
    documents: list[str],
    top_keywords: int = 5,
) -> list[list[str]]:
    if top_keywords <= 0:
        raise ValueError("Nombre de mots-cles invalide")

    if not documents:
        return []

    vectorizer = TfidfVectorizer(
        lowercase=True,
        stop_words=STOP_WORDS,
        ngram_range=(1, 2),
        token_pattern=r"(?u)\b\w{2,}\b",
        sublinear_tf=True,
    )

    try:
        matrix = vectorizer.fit_transform(documents)
    except ValueError as exc:
        if "empty vocabulary" not in str(exc):
            raise

        return [[] for _ in documents]

    vocabulary = vectorizer.get_feature_names_out()

    results = []

    for row_index in range(len(documents)):
        row = matrix[row_index].toarray().ravel()

        ranked = sorted(
            (
                index
                for index, score in enumerate(row)
                if score > 0
            ),
            key=lambda index: (
                -float(row[index]),
                vocabulary[index],
            ),
        )

        keywords = []

        for index in ranked:
            term = str(vocabulary[index])

            if any(
                set(term.split()) <= set(word.split())
                for word in keywords
            ):
                continue

            keywords.append(term)

            if len(keywords) >= top_keywords:
                break

        results.append(keywords)

    return results


def build_theme_name(
    keywords: list[str],
    label: int,
) -> str:
    if not keywords:
        return f"Theme {label}"

    selected = []

    for keyword in keywords:
        words = set(keyword.split())

        if any(
            words & set(existing.split())
            for existing in selected
        ):
            continue

        selected.append(keyword)

        if len(selected) == 2:
            break

    return " — ".join(
        word[0].upper() + word[1:]
        for word in selected
    )


def name_themes(
    articles: list[dict],
    labels: np.ndarray,
    top_keywords: int = 5,
) -> list[dict]:
    if len(articles) != len(labels):
        raise ValueError(
            "Nombre de labels incompatible"
        )

    groups = {}

    for article, label in zip(
        articles,
        labels,
        strict=True,
    ):
        label = int(label)

        if label < 0:
            continue

        groups.setdefault(label, []).append(article)

    ordered_labels = sorted(groups)

    documents = [
        "\n".join(
            article.get("titre") or ""
            for article in groups[label]
        )
        for label in ordered_labels
    ]

    keywords_by_theme = extract_keywords(
        documents,
        top_keywords=top_keywords,
    )

    themes = []

    for label, keywords in zip(
        ordered_labels,
        keywords_by_theme,
        strict=True,
    ):
        members = groups[label]

        themes.append(
            {
                "label": label,
                "nom": build_theme_name(
                    keywords,
                    label,
                ),
                "mots_cles": keywords,
                "taille": len(members),
                "nombre_sources": len(
                    {
                        article["source"]
                        for article in members
                    }
                ),
                "article_ids": [
                    article["id"]
                    for article in members
                ],
            }
        )

    return sorted(
        themes,
        key=lambda theme: (
            -theme["taille"],
            theme["label"],
        ),
    )
