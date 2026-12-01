
import re
import unicodedata
from datetime import UTC, datetime
from html import unescape
from html.parser import HTMLParser

from dateutil.parser import parse

MAX_SUMMARY_LENGTH = 500


class HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.ignored = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.ignored += 1
        elif tag in {"p", "br", "div", "li"}:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.ignored = max(0, self.ignored - 1)
        elif tag in {"p", "div", "li"}:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.ignored:
            self.parts.append(data)

    def get_text(self):
        return "".join(self.parts)


def fix_encoding(value: str) -> str:
    """Corrige les erreurs d'encodage UTF-8 courantes."""
    if any(marker in value for marker in ("Ã", "Â", "â€")):
        try:
            return value.encode("cp1252").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return value

    return value


def normalize_text(value: str | None) -> str:
    """Nettoie le HTML, les entités et les espaces."""
    if not value:
        return ""

    value = fix_encoding(value)
    value = unescape(value)

    parser = HTMLTextExtractor()
    parser.feed(value)
    parser.close()

    text = parser.get_text()
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def normalize_title(value: str | None) -> str:
    """Produit un titre comparable pour le dédoublonnage."""
    text = normalize_text(value).casefold()

    text = re.sub(r"[^\w\s]", " ", text)

    return " ".join(text.split())


def normalize_summary(
    value: str | None,
    max_length: int = MAX_SUMMARY_LENGTH,
) -> str:
    """Nettoie et limite la longueur d'un résumé."""
    if max_length <= 0:
        raise ValueError("La longueur maximale doit être positive")

    text = normalize_text(value)

    if len(text) <= max_length:
        return text

    return text[:max_length].rstrip()


def normalize_date(value: str | None) -> datetime | None:
    """Convertit une date valide en UTC."""
    if not value:
        return None

    try:
        date = parse(value)
    except (ValueError, TypeError, OverflowError):
        return None

    if date.tzinfo is None:
        return None

    return date.astimezone(UTC)


def normalize_article(article: dict) -> dict:
    """Normalise un article sans modifier les données brutes."""
    return {
        "id": article["id"],
        "source": article["source"],
        "lien": article["lien"],
        "titre": normalize_text(article.get("titre")),
        "titre_normalise": normalize_title(article.get("titre")),
        "resume": normalize_summary(article.get("resume")),
        "publie_le": normalize_date(article.get("publie_le")),
        "recupere_le": normalize_date(article.get("recupere_le")),
        "rubrique": [
            normalize_text(tag)
            for tag in (article.get("rubrique") or [])
            if isinstance(tag, str) and normalize_text(tag)
        ],
    }
