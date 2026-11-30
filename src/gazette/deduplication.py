
from dataclasses import dataclass

from gazette.normalization import normalize_title

JACCARD_THRESHOLD = 0.85
MIN_TITLE_WORDS = 5


@dataclass(frozen=True)
class Duplicate:
    rule: str
    reference_id: str
    similarity: float


def tokenize(title: str) -> set[str]:
    """Transforme un titre en ensemble de mots."""
    return set(normalize_title(title).split())


def jaccard_similarity(title_a: str, title_b: str) -> float:
    """Calcule la similarité de Jaccard entre deux titres."""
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
    """Recherche un doublon parmi les articles conservés."""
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

    # Priorité aux doublons exacts.
    for candidate in references:
        candidate_title = normalize_title(candidate["titre"])

        if title == candidate_title:
            return Duplicate(
                rule="R08_doublon_exact",
                reference_id=candidate["id"],
                similarity=1.0,
            )

    # Évite les comparaisons approximatives de titres courts.
    if len(tokenize(title)) < MIN_TITLE_WORDS:
        return None

    best_match = None

    for candidate in references:
        candidate_title = candidate["titre"]

        if len(tokenize(candidate_title)) < MIN_TITLE_WORDS:
            continue

        similarity = jaccard_similarity(
            title,
            candidate_title,
        )

        if similarity < threshold:
            continue

        if best_match is None or similarity > best_match.similarity:
            best_match = Duplicate(
                rule="R09_doublon_proche",
                reference_id=candidate["id"],
                similarity=similarity,
            )

    return best_match
