from pathlib import Path

from gazette.collector import parse_feed


def test_parse_raw_rss():
    fixture = (
        Path(__file__).parent
        / "fixtures"
        / "sample.xml"
    )

    articles = parse_feed(
        fixture.read_bytes(),
        "Source test",
    )

    assert articles

    required_fields = {
        "id",
        "source",
        "lien",
        "titre",
        "resume",
        "publie_le",
        "recupere_le",
        "rubrique",
        "payload",
    }

    for article in articles:
        assert required_fields == set(article)
        assert article["source"] == "Source test"


def test_parse_atom():
    content = b"""
    <feed xmlns="http://www.w3.org/2005/Atom">
      <title>Flux de test</title>
      <id>urn:test:feed</id>
      <updated>2026-11-30T10:00:00Z</updated>
      <entry>
        <title>Article Atom</title>
        <id>urn:test:article</id>
        <link href="https://example.com/atom"/>
        <updated>2026-11-30T10:00:00Z</updated>
        <summary>Resume de test</summary>
      </entry>
    </feed>
    """

    articles = parse_feed(content, "Source Atom")

    assert len(articles) == 1
    assert articles[0]["titre"] == "Article Atom"
    assert articles[0]["publie_le"] == "2026-11-30T10:00:00Z"