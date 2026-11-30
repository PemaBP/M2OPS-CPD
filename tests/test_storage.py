import json

from gazette.storage import save_article


def test_two_passes_no_duplicates(tmp_path):
    article = {
        "source": "Franceinfo",
        "lien": "https://example.com/article-1",
        "titre": "Un article de test",
    }

    assert save_article(article, tmp_path) is True
    assert save_article(article, tmp_path) is False

    files = list(tmp_path.glob("*.json"))

    assert len(files) == 1

    saved = json.loads(
        files[0].read_text(encoding="utf-8")
    )

    assert saved["titre"] == article["titre"]
    assert saved["source"] == article["source"]
    assert saved["id"]


def test_same_link_different_sources(tmp_path):
    article = {
        "source": "Source A",
        "lien": "https://example.com/article-1",
        "titre": "Un article",
    }

    assert save_article(article, tmp_path)

    article["source"] = "Source B"

    assert save_article(article, tmp_path)
    assert len(list(tmp_path.glob("*.json"))) == 2