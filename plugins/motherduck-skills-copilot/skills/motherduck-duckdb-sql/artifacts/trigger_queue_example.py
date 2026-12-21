"""Queue committed orders for a scheduled Flight. No Flight or external service is called."""

import json

from _md_example import artifact_session


def check_trigger_target(conn, database: str, expected_queue: str) -> None:
    """Check this example's fully qualified destination before firing the trigger."""
    definitions = conn.execute(
        """SELECT sql FROM duckdb_triggers()
           WHERE database_name = ? AND schema_name = 'main'
             AND table_name = 'orders' AND trigger_name = 'enqueue_orders'""",
        [database],
    ).fetchall()
    if len(definitions) != 1 or not definitions[0][0]:
        raise RuntimeError("Missing or ambiguous trigger definition")
    # DuckDB can drop optional identifier quotes when serializing this fixed DDL.
    # Check the target as stored, not just the catalog that contains the trigger.
    sql = definitions[0][0].replace('"', '')
    target = expected_queue.replace('"', '')
    if f"INSERT INTO {target} " not in sql:
        raise RuntimeError("Inspect the trigger destination before writing to this database")


def main() -> None:
    with artifact_session(slug="trigger_queue", database_keys=["demo"]) as session:
        conn = session.conn
        orders = session.table("demo", "main", "orders")
        queue = session.table("demo", "main", "pending_orders")
        conn.execute(f"CREATE TABLE {orders} (order_id BIGINT, payload VARIANT)")
        conn.execute(f"CREATE TABLE {queue} (order_id BIGINT, event_type VARCHAR)")
        conn.execute(f"""
            CREATE TRIGGER enqueue_orders AFTER INSERT ON {orders}
            REFERENCING NEW TABLE AS inserted
            FOR EACH STATEMENT
            INSERT INTO {queue}
            SELECT order_id, payload.event_type::VARCHAR FROM inserted
        """)
        # A local-file import can preserve the rows while omitting the trigger.
        # Check the definition as well as the transactional behavior below.
        check_trigger_target(conn, session.database_name("demo"), queue)

        # Parse JSON text first. Casting text directly to VARIANT would store a string.
        conn.execute(f"""
            INSERT INTO {orders}
            SELECT order_id, event_json::JSON::VARIANT FROM (VALUES
                (1, '{{"event_type":"sale","coupon":"ABC"}}'),
                (2, '{{"event_type":"refund","reason":"duplicate"}}')
            ) AS batch(order_id, event_json)
        """)
        conn.execute("BEGIN")
        try:
            conn.execute(f"INSERT INTO {orders} VALUES (3, ?::JSON::VARIANT)", ['{"event_type":"sale"}'])
            if conn.execute(f"SELECT count(*) FROM {queue}").fetchone()[0] != 3:
                raise RuntimeError("The trigger did not enqueue the third order in the transaction")
        finally:
            conn.execute("ROLLBACK")

        pending = conn.execute(f"SELECT order_id, event_type FROM {queue} ORDER BY order_id").fetchall()
        if pending != [(1, "sale"), (2, "refund")]:
            raise RuntimeError(f"Unexpected committed work: {pending}")
        print(json.dumps({"backend": session.describe(), "pending": pending}))


if __name__ == "__main__":
    main()
