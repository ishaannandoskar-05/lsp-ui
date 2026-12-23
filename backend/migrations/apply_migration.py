"""Apply a migration SQL file transactionally using DATABASE_URL from .env.

Usage: python backend/migrations/apply_migration.py <migration.sql>

The connection string is read programmatically; it is never printed.
"""

import sys
from pathlib import Path

import psycopg2
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

BASE = Path(__file__).resolve().parents[1]


def connect():
    config = dotenv_values(BASE / ".env")
    url = make_url(config["DATABASE_URL"])
    return psycopg2.connect(
        host=url.host,
        port=url.port or 5432,
        user=url.username,
        password=url.password,
        dbname=url.database,
    )


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: apply_migration.py <migration.sql>")
        return 2

    sql_path = Path(sys.argv[1])
    if not sql_path.is_file():
        print(f"Migration file not found: {sql_path.name}")
        return 2

    sql = sql_path.read_text(encoding="utf-8")
    connection = connect()
    connection.autocommit = True
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql)
    except Exception as exc:
        connection.rollback()
        print(f"Migration {sql_path.name} failed: {type(exc).__name__}")
        return 1
    finally:
        connection.close()

    print(f"Applied migration: {sql_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
