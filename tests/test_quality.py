
from gazette.quality import evaluate_quality


def make_stats(total=100, rejected=10):
    return {
        "par_source": {
            "DNA": {
                "entrants": total,
                "conserves": total - rejected,
                "rejetes": rejected,
            },
        },
    }


def test_quality_ok():
    result = evaluate_quality(0, 0, make_stats())

    assert result["statut"] == "OK"
    assert result["nombre_violations"] == 0
    assert result["violations"] == []


def test_future_dates():
    result = evaluate_quality(2, 0, make_stats())

    assert result["statut"] == "ECHEC"
    assert result["dates_futures"] == 2
    assert result["violations"][0]["controle"] == "Q01_dates_futures"


def test_empty_titles():
    result = evaluate_quality(0, 3, make_stats())

    assert result["statut"] == "ECHEC"
    assert result["titres_vides"] == 3
    assert result["violations"][0]["controle"] == "Q02_titres_vides"


def test_high_rejection_rate():
    result = evaluate_quality(
        0,
        0,
        make_stats(total=100, rejected=85),
    )

    assert result["statut"] == "ECHEC"
    assert result["violations"][0]["controle"] == "Q03_taux_rejet"
    assert result["violations"][0]["source"] == "DNA"
    assert result["taux_rejet_par_source"]["DNA"] == 85.0


def test_rejection_rate_at_threshold():
    result = evaluate_quality(
        0,
        0,
        make_stats(total=100, rejected=80),
    )

    assert result["statut"] == "OK"


def test_no_incoming_articles():
    result = evaluate_quality(
        0,
        0,
        make_stats(total=0, rejected=0),
    )

    assert result["statut"] == "OK"
    assert result["taux_rejet_par_source"] == {}


def test_multiple_violations():
    result = evaluate_quality(
        2,
        3,
        make_stats(total=100, rejected=90),
    )

    assert result["statut"] == "ECHEC"
    assert result["nombre_violations"] == 3


def test_multiple_sources():
    stats = {
        "par_source": {
            "DNA": {
                "entrants": 100,
                "conserves": 90,
                "rejetes": 10,
            },
            "Le Bien Public": {
                "entrants": 100,
                "conserves": 5,
                "rejetes": 95,
            },
        },
    }

    result = evaluate_quality(0, 0, stats)

    assert result["nombre_violations"] == 1
    assert result["violations"][0]["source"] == "Le Bien Public"


def test_empty_passage():
    result = evaluate_quality(
        0,
        0,
        {"par_source": {}},
    )

    assert result["statut"] == "OK"
    assert result["nombre_violations"] == 0
