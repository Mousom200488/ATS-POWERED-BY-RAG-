from app.config import normalize_database_url


def test_normalizes_sqlalchemy_postgres_url_for_psycopg():
    assert normalize_database_url(
        "postgresql+psycopg://ats:secret@postgres:5432/ats"
    ) == "postgresql://ats:secret@postgres:5432/ats"


def test_leaves_psycopg_url_unchanged():
    url = "postgresql://ats:secret@postgres:5432/ats"
    assert normalize_database_url(url) == url