"""Migrate public.users into loan.customer + loan.app_user (NOT RUN YET).

Safety:
  - Requires BOTH --apply and --dob-values-are-real flags. dob.csv currently
    contains placeholder dates, so this script is intentionally inert by default.
  - Reads DATABASE_URL and dob.csv programmatically; prints counts only.
  - password_hash is carried over verbatim; no PAN, password or hash is printed.
  - Idempotent: users whose email or PAN already exists in the loan schema are skipped.
  - Runs in one transaction; invalid rows are skipped and counted.
  - Never modifies public.users.
"""

import argparse
import csv
import re
from datetime import date
from pathlib import Path

import psycopg2
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

BASE = Path(__file__).resolve().parents[1]
PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")


def load_dobs(path: Path) -> dict[int, date]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {"user_id", "birth_or_incorporation_date"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError("dob.csv must have user_id and birth_or_incorporation_date columns")
        result: dict[int, date] = {}
        for row in reader:
            try:
                result[int(row["user_id"])] = date.fromisoformat(
                    row["birth_or_incorporation_date"].strip()
                )
            except (TypeError, ValueError):
                continue
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--dob-values-are-real", action="store_true")
    args = parser.parse_args()
    if not (args.apply and args.dob_values_are_real):
        print("Not run: pass --apply --dob-values-are-real after replacing placeholder DOBs.")
        return 0

    config = dotenv_values(BASE / ".env")
    url = make_url(config["DATABASE_URL"])
    dobs = load_dobs(BASE / "dob.csv")

    conn = psycopg2.connect(
        host=url.host,
        port=url.port or 5432,
        user=url.username,
        password=url.password,
        dbname=url.database,
    )
    counts = {"migrated": 0, "skipped_invalid_pan": 0,
              "skipped_missing_dob": 0, "skipped_duplicate": 0}
    try:
        with conn.cursor() as cur:
            cur.execute(
                "select id, full_name, email, phone_number, pan_number, "
                "password_hash, is_active, created_at from public.users order by id"
            )
            users = cur.fetchall()
            for user_id, full_name, email, phone, pan, password_hash, is_active, created_at in users:
                normalized_pan = (pan or "").strip().upper()
                if not PAN_RE.fullmatch(normalized_pan):
                    counts["skipped_invalid_pan"] += 1
                    continue
                dob = dobs.get(user_id)
                if dob is None:
                    counts["skipped_missing_dob"] += 1
                    continue
                cur.execute("select 1 from loan.app_user where email=%s", (email,))
                if cur.fetchone():
                    counts["skipped_duplicate"] += 1
                    continue
                cur.execute("select 1 from loan.customer where pan=%s", (normalized_pan,))
                if cur.fetchone():
                    counts["skipped_duplicate"] += 1
                    continue

                cur.execute(
                    "insert into loan.customer "
                    "(customer_type, full_name, birth_or_incorporation_date, pan, mobile, email, created_at) "
                    "values ('INDIVIDUAL', %s, %s, %s, %s, %s, %s) returning customer_id",
                    (full_name, dob, normalized_pan, phone, email, created_at),
                )
                customer_id = cur.fetchone()[0]
                cur.execute(
                    "insert into loan.app_user "
                    "(user_id, customer_id, email, password_hash, is_active, created_at) "
                    "overriding system value values (%s, %s, %s, %s, %s, %s)",
                    (user_id, customer_id, email, password_hash, is_active, created_at),
                )
                counts["migrated"] += 1
        conn.commit()
    except Exception as exc:
        conn.rollback()
        print(f"Migration failed and rolled back: {type(exc).__name__}")
        return 1
    finally:
        conn.close()

    print("migrated:", counts["migrated"])
    print("skipped (invalid PAN):", counts["skipped_invalid_pan"])
    print("skipped (missing DOB):", counts["skipped_missing_dob"])
    print("skipped (already migrated):", counts["skipped_duplicate"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
