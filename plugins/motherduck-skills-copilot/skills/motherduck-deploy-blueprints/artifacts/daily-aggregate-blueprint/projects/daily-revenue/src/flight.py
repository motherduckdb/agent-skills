"""Publish only the daily aggregate. The deployment identity owns the data and share."""

from __future__ import annotations

import os
import re

import duckdb


def destination() -> str:
    # Config is passed as environment variables. Never fall back to production.
    name = os.environ["database"]
    if not re.fullmatch(r"skills_daily_revenue(?:_preview_[a-z0-9_]+)?", name):
        raise ValueError("Expected the example database or a branch-scoped preview")
    if os.environ["share"] != name:
        raise ValueError("The example uses a matching database and share name")
    return name


def refresh(con: duckdb.DuckDBPyConnection, database: str) -> None:
    # Replace the VALUES clause with a complete, validated source for a real project.
    # Only the aggregate is persisted in the published database.
    con.execute(f"""
        CREATE OR REPLACE TABLE "{database}"."main"."daily_revenue" AS
        SELECT ordered_on, count(*) AS order_count,
               sum(amount)::DECIMAL(18, 2) AS total_revenue,
               current_timestamp AS loaded_at_utc
        FROM (VALUES
            (DATE '2026-01-01', 120.00),
            (DATE '2026-01-01', 75.00),
            (DATE '2026-01-02', 210.00)
        ) AS orders(ordered_on, amount)
        GROUP BY ordered_on
    """)


def main() -> None:
    database = destination()
    with duckdb.connect("md:") as con:
        print("@flight-run refresh running", flush=True)
        existing = con.execute(
            'SELECT source_db_name, access, visibility, "update" '
            'FROM MD_INFORMATION_SCHEMA.OWNED_SHARES WHERE lower(name) = ?',
            [database],
        ).fetchall()
        if existing and existing != [(database, "RESTRICTED", "HIDDEN", "MANUAL")]:
            raise RuntimeError("Existing share does not match the intended source and access policy")
        if not existing:
            # A name collision must not overwrite an unrelated database.
            con.execute(f'CREATE DATABASE "{database}"')
        refresh(con, database)
        print("@flight-run refresh ok", flush=True)
        print("@flight-run publish running", flush=True)
        if not existing:
            con.execute(
                f'CREATE SHARE "{database}" FROM "{database}" '
                '(ACCESS RESTRICTED, VISIBILITY HIDDEN, UPDATE MANUAL)'
            )
        else:
            con.execute(f'UPDATE SHARE "{database}"')
        print("@flight-run publish ok", flush=True)


if __name__ == "__main__":
    main()
