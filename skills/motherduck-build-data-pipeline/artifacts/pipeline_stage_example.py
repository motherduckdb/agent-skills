import json
import tempfile
from pathlib import Path

import duckdb

from _md_example import artifact_session


def fetch_rows(conn: duckdb.DuckDBPyConnection, sql: str) -> list[dict]:
    cursor = conn.execute(sql)
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def sql_string(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def write_pipeline(
    conn: duckdb.DuckDBPyConnection,
    *,
    raw_table: str,
    staging_table: str,
    analytics_table: str,
    parquet_path: Path,
) -> None:
    """Write all pipeline stages through one connection in a bounded batch.

    Each relation is replaced from the preceding stage so a retry does not
    append duplicate rows or leave a stale aggregate behind. Keeping the
    writes on the caller's single connection also makes the writer boundary
    explicit when the stage databases are remote.
    """
    conn.execute(
        f"""
        CREATE OR REPLACE TABLE {raw_table} AS
        SELECT *
        FROM read_parquet({sql_string(str(parquet_path))})
        """
    )

    conn.execute(
        f"""
        CREATE OR REPLACE TABLE {staging_table} AS
        WITH ranked AS (
          SELECT *,
                 ROW_NUMBER() OVER (
                   PARTITION BY order_id
                   ORDER BY updated_at DESC
                 ) AS row_num
          FROM {raw_table}
        )
        SELECT order_id, customer_id, order_date, total_amount
        FROM ranked
        WHERE row_num = 1
        """
    )

    conn.execute(
        f"""
        CREATE OR REPLACE TABLE {analytics_table} AS
        SELECT
          order_date,
          COUNT(*) AS order_count,
          SUM(total_amount) AS total_revenue,
          AVG(total_amount) AS avg_order_value
        FROM {staging_table}
        GROUP BY 1
        ORDER BY 1
        """
    )


def stage_extract(conn: duckdb.DuckDBPyConnection, parquet_path: Path) -> None:
    """Create the small input extract used by both the first run and replay."""
    conn.execute(
        """
        CREATE OR REPLACE TEMP TABLE stage_orders_extract AS
        SELECT *
        FROM (
          VALUES
            (1, 101, DATE '2026-03-01', 120.0, TIMESTAMP '2026-03-01 10:00:00'),
            (1, 101, DATE '2026-03-01', 120.0, TIMESTAMP '2026-03-01 12:00:00'),
            (2, 102, DATE '2026-03-02', 75.0, TIMESTAMP '2026-03-02 09:00:00'),
            (3, 103, DATE '2026-03-03', 210.0, TIMESTAMP '2026-03-03 11:00:00')
        ) AS source_rows(order_id, customer_id, order_date, total_amount, updated_at)
        """
    )
    conn.execute(
        f"""
        COPY stage_orders_extract
        TO {sql_string(str(parquet_path))}
        (FORMAT PARQUET)
        """
    )


def stage_snapshot(
    conn: duckdb.DuckDBPyConnection,
    *,
    raw_table: str,
    staging_table: str,
    analytics_table: str,
) -> dict[str, list[dict]]:
    """Return a stable, bounded snapshot for the local replay regression."""
    return {
        "raw": fetch_rows(conn, f"SELECT COUNT(*) AS row_count FROM {raw_table}"),
        "staging": fetch_rows(conn, f"SELECT COUNT(*) AS row_count FROM {staging_table}"),
        "analytics": fetch_rows(conn, f"SELECT * FROM {analytics_table} ORDER BY order_date LIMIT 100"),
    }


def main() -> None:
    with artifact_session(
        slug="motherduck-build-data-pipeline",
        database_keys=["raw", "staging", "analytics"],
    ) as session:
        conn = session.conn
        raw_table = session.table("raw", "main", "orders_landing")
        staging_table = session.table("staging", "main", "orders_deduped")
        analytics_table = session.table("analytics", "main", "daily_revenue")

        with tempfile.TemporaryDirectory(prefix="md_pipeline_stage_") as tmpdir:
            parquet_path = Path(tmpdir) / "orders_landing.parquet"
            stage_extract(conn, parquet_path)
            write_pipeline(
                conn,
                raw_table=raw_table,
                staging_table=staging_table,
                analytics_table=analytics_table,
                parquet_path=parquet_path,
            )

            # Replaying a local batch is a cheap regression check for the
            # CREATE OR REPLACE contract. Avoid a second remote write batch so
            # the MotherDuck example remains bounded and cost predictable.
            first_snapshot = stage_snapshot(
                conn,
                raw_table=raw_table,
                staging_table=staging_table,
                analytics_table=analytics_table,
            )
            if session.mode == "local":
                write_pipeline(
                    conn,
                    raw_table=raw_table,
                    staging_table=staging_table,
                    analytics_table=analytics_table,
                    parquet_path=parquet_path,
                )
                if stage_snapshot(
                    conn,
                    raw_table=raw_table,
                    staging_table=staging_table,
                    analytics_table=analytics_table,
                ) != first_snapshot:
                    raise RuntimeError("local pipeline replay changed stage output")

        result = {
            "backend": session.describe(),
            "ingestion_mode": "bulk_parquet_stage",
            "stages": {
                "raw": first_snapshot["raw"],
                "staging": first_snapshot["staging"],
                "analytics": first_snapshot["analytics"],
            },
        }
        print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
