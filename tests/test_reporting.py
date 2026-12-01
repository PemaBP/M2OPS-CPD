
import json

from gazette.reporting import (
    build_markdown,
    rejection_rate,
    write_reports,
)


def make_stats():
    return {
        "date": "2026-12-01T08:00:00+00:00",
        "entrants": 10,
        "conserves": 8,
        "rejetes": 2,
        "deja_traites": 0,
        "par_regle": {
            "R08_doublon_exact": 2,
        },
        "par_source": {
            "DNA": {
                "entrants": 10,
                "conserves": 8,
                "rejetes": 2,
            },
        },
        "top_rejets": [
            {
                "id": "article-001",
                "source": "DNA",
                "titre": "Un article en double",
                "lien": "https://example.com/article",
                "regle": "R08_doublon_exact",
                "motif": "Similarité : 1.0000",
                "article_reference_id": "article-002",
            },
        ],
    }


def test_rejection_rate():
    assert rejection_rate(2, 10) == 20.0


def test_rejection_rate_empty():
    assert rejection_rate(0, 0) == 0.0


def test_markdown_content():
    report = build_markdown(make_stats())

    assert "Articles entrants : 10" in report
    assert "Articles conservés : 8" in report
    assert "20.00 %" in report
    assert "R08_doublon_exact" in report
    assert "Un article en double" in report
    assert "article-002" in report


def test_markdown_no_rejections():
    stats = make_stats()
    stats["entrants"] = 0
    stats["conserves"] = 0
    stats["rejetes"] = 0
    stats["par_regle"] = {}
    stats["par_source"] = {}
    stats["top_rejets"] = []

    report = build_markdown(stats)

    assert "Aucun article rejeté" in report


def test_write_reports(tmp_path):
    stats = make_stats()

    write_reports(stats, tmp_path)

    assert len(list(tmp_path.glob("*.md"))) == 2
    assert len(list(tmp_path.glob("*.json"))) == 1

    daily = tmp_path / "qualite-2026-12-01.md"
    assert daily.exists()

    json_file = next(tmp_path.glob("*.json"))

    content = json.loads(
        json_file.read_text(encoding="utf-8")
    )

    assert content == stats


def test_daily_archive(tmp_path):
    stats = make_stats()

    write_reports(stats, tmp_path)

    stats["date"] = "2026-12-01T08:30:00+00:00"

    write_reports(stats, tmp_path)

    daily = tmp_path / "qualite-2026-12-01.md"
    content = daily.read_text(encoding="utf-8")

    assert content.count("# Rapport de qualité") == 2
    assert len(list(tmp_path.glob("*.json"))) == 2
