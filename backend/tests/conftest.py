"""Shared pytest fixtures.

The loan models use a ``loan`` schema and PostgreSQL defaults. Tests use a
single in-memory SQLite connection with an attached ``loan`` schema so that
the same model definitions can be exercised without touching PostgreSQL.
"""

import pytest
from sqlalchemy import event
from sqlalchemy.pool import StaticPool

from app import create_app
from app.extensions import db


@pytest.fixture()
def app():
    """Create a fresh Flask app and isolated in-memory loan schema per test."""
    test_app = create_app(
        config_name="testing",
        config_overrides={
            "CORS_ORIGINS": ["http://localhost:5173"],
            "LOGIN_RATE_LIMIT_MAX_ATTEMPTS": 3,
            "LOGIN_RATE_LIMIT_WINDOW_SECONDS": 60,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SQLALCHEMY_ENGINE_OPTIONS": {
                "poolclass": StaticPool,
                "connect_args": {"check_same_thread": False},
            },
        },
    )

    def attach_loan_schema(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("ATTACH DATABASE ':memory:' AS loan")
        cursor.close()

    with test_app.app_context():
        engine = db.engine
        event.listen(engine, "connect", attach_loan_schema)
        try:
            db.create_all()
            yield test_app
        finally:
            db.session.remove()
            db.drop_all()
            event.remove(engine, "connect", attach_loan_schema)


@pytest.fixture()
def client(app):
    """Return a Flask test client."""
    return app.test_client()
