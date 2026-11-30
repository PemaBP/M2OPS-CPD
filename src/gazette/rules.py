
import re
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Rejection:
    rule: str
    reason: str


CONTENT_RULES = (
    (
        "R01_publi",
        (r"\b(publi[- ]?reportage|contenu partenaire|"
        r"contenu sponsorisé|article sponsorisé)\b"),
        "Contenu publicitaire ou sponsorisé",
    ),
    (
        "R02_horoscope",
        r"\b(horoscope|horoscopes)\b",
        "Contenu astrologique",
    ),
    (
        "R03_tv",
        (r"\b(programme tv|programme télé|"
        r"ce soir à la télé)\b"),
        "Programme télévisé",
    ),
    (
        "R04_jeux",
        (r"\b(espace jeux|mots fléchés|mots croisés|"
        r"sudoku|jeu[- ]concours)\b"),
        "Jeu ou contenu ludique",
    ),
    (
        "R10_commerce",
        (r"\b(code promo|code promotionnel|"
        r"offre promotionnelle|vente flash)\b"),
        "Promotion commerciale",
    ),
    (
        "R11_sondage",
        (r"^(sondage\s*:|approuvez-vous\b|"
        r"êtes-vous favorable\b|votez\b)"),
        "Sondage participatif",
    ),
)


def evaluate_article(
    article: dict,
    now: datetime,
) -> Rejection | None:
    """Retourne le premier motif de rejet ou None."""
    if not article.get("titre", "").strip():
        return Rejection(
            "R05_titre_vide",
            "Le titre est vide",
        )

    published = article.get("publie_le")
    retrieved = article.get("recupere_le")

    if published is None or retrieved is None:
        return Rejection(
            "R07_date_invalide",
            "Date de publication ou de collecte invalide",
        )

    if published > now:
        return Rejection(
            "R06_date_future",
            "La date de publication est dans le futur",
        )

    title = article["titre"].casefold()
    tags = " ".join(article.get("rubrique") or [])
    text = f"{title} {tags}".casefold()

    for rule, pattern, reason in CONTENT_RULES:
        target = title if rule == "R11_sondage" else text

        if re.search(pattern, target, re.IGNORECASE):
            return Rejection(rule, reason)

    return None
