import hashlib
import json
import os
import tempfile
from pathlib import Path


def article_id(source: str, lien: str) -> str:
    key = f"{source}\0{lien}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def save_article(article: dict, output_dir="articles_bruts") -> bool:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    identifier = article_id(
        article["source"],
        article["lien"],
    )

    article = {**article, "id": identifier}
    path = directory / f"{identifier}.json"

    if path.exists():
        return False

    content = json.dumps(
        article,
        ensure_ascii=False,
        indent=2,
    )

    fd, temp_path = tempfile.mkstemp(
        dir=directory,
        suffix=".tmp",
    )

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            file.write(content)

        try:
            os.link(temp_path, path)
        except FileExistsError:
            return False

        return True

    finally:
        Path(temp_path).unlink(missing_ok=True)