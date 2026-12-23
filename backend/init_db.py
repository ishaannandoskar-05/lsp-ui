"""Initialize the PostgreSQL database schema for the LSP backend."""

import sys

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

from app import create_app
from app.extensions import db


def ensure_database_exists(database_url: str) -> None:
    """Create the target PostgreSQL database if it does not already exist."""
    url = make_url(database_url)
    if not url.drivername.startswith("postgresql"):
        return

    target_db = url.database
    if not target_db:
        raise ValueError("DATABASE_URL must include a database name (e.g., lsp_database).")

    admin_url = url.set(database="postgres")
    engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    try:
        with engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :db_name"),
                {"db_name": target_db},
            ).scalar()
            if not exists:
                safe_db_ident = target_db.replace('"', '""')
                conn.execute(text(f'CREATE DATABASE "{safe_db_ident}"'))
                print(f"Created PostgreSQL database '{target_db}'.")
            else:
                print(f"PostgreSQL database '{target_db}' already exists.")
    finally:
        engine.dispose()


def init_tables() -> None:
    """Create all SQLAlchemy tables in the configured database."""
    app = create_app()
    database_url = app.config["SQLALCHEMY_DATABASE_URI"]
    ensure_database_exists(database_url)

    with app.app_context():
        db.create_all()
        print("Created/verified tables: users, token_blocklist.")


if __name__ == "__main__":
    try:
        init_tables()
    except SQLAlchemyError as exc:
        print(f"Database initialization failed: {exc}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"Initialization error: {exc}", file=sys.stderr)
        sys.exit(1)
