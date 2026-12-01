
import re
from dataclasses import dataclass

from gazette.normalization import normalize_text, normalize_title

JACCARD_THRESHOLD = 0.85
MIN_TITLE_WORDS = 5

NEGATION_WORDS = {
    "ne",
    "n",
    "pas",
    "jamais",
    "aucun",
    "aucune",
    "sans",
    "ni",
    "non",
}


@dataclass(frozen=True)
class Duplicate:
    rule: str
    reference_id: str
    similarity: float


def tokenize(title: str) -> set[str]:
    return set(normalize_title(title).split())


def extract_numbers(title: str) -> set[str]:
    """Extrait les nombres présents dans un titre."""
    text = normalize_text(title)

    return {
        number.replace(",", ".")
        for number in re.findall(
            r"\d+(?:[.,]\d+)?",
            text,
        )
    }


def extract_negations(title: str) -> set[str]:
    """Identifie les marqueurs de négation."""
    return tokenize(title) & NEGATION_WORDS


def compatible_titles(title_a: str, title_b: str) -> bool:
    """Vérifie la compatibilité des nombres et négations."""
    if extract_numbers(title_a) != extract_numbers(title_b):
        return False

    return extract_negations(title_a) == extract_negations(title_b)


def jaccard_similarity(title_a: str, title_b: str) -> float:
    words_a = tokenize(title_a)
    words_b = tokenize(title_b)

    union = words_a | words_b

    if not union:
        return 0.0

    return len(words_a & words_b) / len(union)


def find_duplicate(
    article: dict,
    candidates: list[dict],
    threshold: float = JACCARD_THRESHOLD,
) -> Duplicate | None:
    if not 0 < threshold <= 1:
        raise ValueError("Seuil de similarité invalide")

    title = normalize_title(article["titre"])

    if not title:
        return None

    references = [
        candidate
        for candidate in candidates
        if candidate["id"] != article["id"]
    ]

    for candidate in references:
        candidate_title = normalize_title(candidate["titre"])

        if title == candidate_title:
            return Duplicate(
                rule="R08_doublon_exact",
                reference_id=candidate["id"],
                similarity=1.0,
            )

    if len(tokenize(title)) < MIN_TITLE_WORDS:
        return None

    best_match = None

    for candidate in references:
        candidate_title = candidate["titre"]

        if len(tokenize(candidate_title)) < MIN_TITLE_WORDS:
            continue

        if not compatible_titles(
            article["titre"],
            candidate_title,
        ):
            continue

        similarity = jaccard_similarity(
            title,
            candidate_title,
        )

        if similarity < threshold:
            continue

        if (
            best_match is None
            or similarity > best_match.similarity
        ):
            best_match = Duplicate(
                rule="R09_doublon_proche",
                reference_id=candidate["id"],
                similarity=similarity,
            )

    return best_match
