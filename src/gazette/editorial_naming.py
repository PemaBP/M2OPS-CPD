
import re
from collections import Counter

from gazette.theme_naming import STOP_WORDS

STOP_WORD_SET = set(STOP_WORDS)


def clean_headline(title):
    title = re.sub(
        r"^\s*(?:en direct|direct|live|vidéo|"
        r"photos?|en images|à lire aussi)"
        r"\s*[,.:–—-]*\s*",
        "",
        title,
        flags=re.IGNORECASE,
    )

    title = re.sub(r"\s+", " ", title)

    return title.strip(" -–—.,;:")


def tokenize(title):
    words = re.findall(
        r"[^\W_]+",
        title.casefold(),
    )

    return {
        word
        for word in words
        if word not in STOP_WORD_SET
        and len(word) > 1
    }


def extract_candidates(title):
    title = clean_headline(title)

    candidates = [title]

    parts = re.split(
        r"\s*[:…]\s*|\. +",
        title,
    )

    for index in range(len(parts)):
        candidates.append(parts[index])

        if index + 1 < len(parts):
            candidates.append(
                ": ".join(parts[index:index + 2])
            )

    return list(
        dict.fromkeys(
            candidate.strip(" -–—.,;:")
            for candidate in candidates
            if candidate.strip()
        )
    )


def build_editorial_name(
    representatives,
    fallback="Actualité",
    max_words=22,
):
    if max_words < 5:
        raise ValueError(
            "max_words doit être supérieur ou égal à 5"
        )

    if not representatives:
        return fallback

    titles = [
        clean_headline(article["titre"])
        for article in representatives
        if article.get("titre")
    ]

    if not titles:
        return fallback

    frequencies = Counter()

    for title in titles:
        frequencies.update(tokenize(title))

    shared_words = {
        word
        for word, count in frequencies.items()
        if count >= 2
    }

    candidates = []

    for rank, title in enumerate(titles):
        for candidate in extract_candidates(title):
            words = candidate.split()
            tokens = tokenize(candidate)

            if not 5 <= len(words) <= max_words:
                continue

            if not tokens:
                continue

            coverage = (
                len(tokens & shared_words)
                / max(len(shared_words), 1)
            )

            precision = (
                len(tokens & shared_words)
                / len(tokens)
            )

            centrality = 1 / (rank + 1)

            score = (
                0.50 * coverage
                + 0.30 * precision
                + 0.20 * centrality
            )

            if "?" in candidate:
                score -= 0.15

            candidates.append(
                (score, candidate)
            )

    if not candidates:
        return titles[0]

    candidates.sort(
        key=lambda item: (
            -item[0],
            len(item[1]),
            item[1],
        )
    )

    name = candidates[0][1]

    return name[0].upper() + name[1:]
