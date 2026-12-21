"""Smoke-test only the files a catalog consumer receives, with no live credentials."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from unittest.mock import patch

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from _lib.motherduck_artifacts import ARTIFACT_TARGETS, expected_user_agent, verify_artifact_output
from _lib.repo import iter_files, read_json_file


def install_artifacts(root: Path, slug: str) -> Path:
    install = root / slug
    entry = read_json_file(ROOT / "skills/catalog.json")[slug]
    for relative in entry["artifacts"]:
        source = ROOT / "skills" / slug
        for file in iter_files(source / relative):
            destination = install / file.relative_to(source)
            destination.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(file, destination)
    return install / "artifacts"


def check_enrichment_cache(root: Path) -> None:
    example = root / "motherduck-build-data-pipeline/artifacts/enrichment_cache.sql"
    with duckdb.connect() as conn:
        rows = conn.execute(example.read_text()).fetchall()
    expected = [
        ("edited", 2, "v2", True, None),
        ("new", 1, "v2", True, None),
        ("new_spec", 1, "v2", True, None),
        ("recovered", 1, "v2", False, "refund"),
        ("retry", 1, "v2", True, None),
        ("unchanged", 1, "v2", False, "shipping"),
    ]
    if rows != expected:
        raise RuntimeError(f"Stale, duplicate or missing enrichment: {rows}")
    print("Passed enrichment invalidation, retry and deduplication")


def check_renamed_trigger(root: Path) -> None:
    directory = root / "motherduck-duckdb-sql/artifacts"
    spec = importlib.util.spec_from_file_location("trigger_example", directory / "trigger_queue_example.py")
    example = importlib.util.module_from_spec(spec)
    with patch.object(sys, "path", [str(directory), *sys.path]):
        spec.loader.exec_module(example)

    # Reattaching the same file under another name preserves the trigger SQL.
    with duckdb.connect() as conn:
        path = str(root / "orders.duckdb").replace("'", "''")
        conn.execute(f"ATTACH '{path}' AS original")
        conn.execute("CREATE TABLE original.main.orders (id INTEGER)")
        conn.execute("CREATE TABLE original.main.pending_orders (id INTEGER)")
        conn.execute("""
            CREATE TRIGGER enqueue_orders AFTER INSERT ON original.main.orders
            REFERENCING NEW TABLE AS inserted FOR EACH STATEMENT
            INSERT INTO original.main.pending_orders SELECT * FROM inserted
        """)
        example.check_trigger_target(conn, "original", "original.main.pending_orders")
        conn.execute("DETACH original")
        conn.execute(f"ATTACH '{path}' AS renamed")
        try:
            example.check_trigger_target(conn, "renamed", "renamed.main.pending_orders")
        except RuntimeError as err:
            if "trigger destination" not in str(err):
                raise
        else:
            raise RuntimeError("The trigger still targets the old attachment")
    print("Passed trigger destination check after renaming an attachment")


def check_generated_dive(root: Path, env: dict[str, str]) -> None:
    """Build the shipped recipe and exercise the writer without cloud or model calls."""
    install_artifacts(root, "motherduck-dive-components")
    directory = install_artifacts(root, "motherduck-build-malleable-dive")
    recipe = directory / "recipes/nyc-311"
    subprocess.run([sys.executable, "build.py", str(recipe)], cwd=directory, env=env, check=True, timeout=60)
    if "useRunFlight" not in (recipe / "dive/index.tsx").read_text():
        raise RuntimeError("Missing interactive Flight hook")

    spec = importlib.util.spec_from_file_location("briefing", recipe / "flight/main.py")
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    engine.use_board(engine.DEFAULT_BOARD)

    with duckdb.connect() as conn:
        with patch.object(engine.duckdb, "connect", return_value=conn):
            engine.connect(bootstrap=False)  # No DDL or source attachment before viewer work.
        conn.execute(f"""ATTACH ':memory:' AS "{engine.DB}" """)
        conn.execute(engine.SPECS_DDL)
        for ddl in engine.LOG_DDL:
            conn.execute(ddl)

        events = [{"e": "open"}, {"e": "annotate", "k": "date", "x": "2026-01-01", "note": "Q1"}]
        engine.record_feedback(conn, json.dumps(events), "fixture")
        feedback = f'"{engine.DB}".main.feedback'
        if conn.sql(f"SELECT count(*) FROM {feedback}").fetchall() != [(2,)]:
            raise RuntimeError("Feedback batch lost events")

        def generate(conn, run, *args):
            run.calls = [("plan", 10, 5, 3, True, None)] * 2
            return {"title": "test"}, {}, [], {}, [{"title": "sample"}], None

        def publish():
            engine.run_one(conn, engine.DEFAULT_BOARD, "ask", "test", "request", "fixture", "", date.today(), None)

        with patch.object(engine, "generate", generate):
            publish()
            conn.execute(f'DROP TABLE "{engine.DB}".main.insights')
            try:
                publish()
            except duckdb.CatalogException:
                pass
            else:
                raise RuntimeError("Expected missing insights table to fail publication")
        for table, expected in (("dive_specs", 1), ("gen_runs", 1), ("llm_calls", 2)):
            if conn.sql(f'SELECT count(*) FROM "{engine.DB}".main.{table}').fetchall() != [(expected,)]:
                raise RuntimeError(f"Partial publication in {table}")
    print("Passed generated Dive build, feedback and publication rollback")


def check_blueprint(root: Path) -> None:
    """Replay the packaged Flight's aggregate without a live connection or grants."""
    directory = install_artifacts(root, "motherduck-deploy-blueprints")
    project = directory / "daily-aggregate-blueprint/projects/daily-revenue"
    spec = importlib.util.spec_from_file_location("flight", project / "src/flight.py")
    flight = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(flight)
    name = "skills_daily_revenue_preview_feature_revenue"
    with patch.dict(os.environ, {"database": name, "share": name}, clear=True):
        with duckdb.connect() as conn:
            conn.execute(f"""ATTACH ':memory:' AS "{name}" """)
            for _ in range(2):
                flight.refresh(conn, flight.destination())
                rows = conn.sql(
                    f'SELECT order_count, total_revenue FROM "{name}".main.daily_revenue ORDER BY ordered_on'
                ).fetchall()
                if rows != [(2, 195), (1, 210)]:
                    raise RuntimeError("Unexpected daily revenue after refresh")
        os.environ["share"] = "skills_daily_revenue"
        try:
            flight.destination()
        except ValueError:
            pass
        else:
            raise RuntimeError("Accepted a production share for a preview database")
    print("Passed Blueprints aggregate replay and mismatched target rejection")


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="skill-files-") as directory:
        root = Path(directory)
        env = {
            "PATH": os.environ["PATH"],
            "HOME": directory,
            "MOTHERDUCK_AGENT_HARNESS": "offline test",
            "MOTHERDUCK_AGENT_LLM": "unknown",
        }
        for target in ARTIFACT_TARGETS:
            script = install_artifacts(root, target.slug) / target.path.name
            output = subprocess.check_output(
                [sys.executable, str(script)], cwd=root, env=env, text=True, timeout=60
            )
            verify_artifact_output(script, output, expected_agent=expected_user_agent(env))
            result = json.loads(output)
            if result["backend"]["mode"] != "local":
                raise RuntimeError(f"{target.slug} must default to local execution")
            if target.slug == "motherduck-build-data-pipeline":
                stages = result["stages"]
                if (stages["raw"][0]["row_count"], stages["staging"][0]["row_count"]) != (4, 3):
                    raise RuntimeError("Pipeline lost raw rows or failed to deduplicate")
                if [float(row["total_revenue"]) for row in stages["analytics"]] != [120, 75, 210]:
                    raise RuntimeError("Unexpected daily revenue after replay")
            if target.slug == "motherduck-build-cfa-app":
                events = {name: {r["event_type"] for r in rows} for name, rows in result["customers"].items()}
                if events != {"acme": {"search", "checkout"}, "globex": {"signup", "invoice_paid"}}:
                    raise RuntimeError("Tenant fixture routed to the wrong database")
            print(f"Passed standalone example: {target.slug}")
        coverage = install_artifacts(root, "motherduck-explore") / "join_coverage.sql"
        with duckdb.connect() as conn:
            rows = conn.execute(coverage.read_text()).fetchall()
        if rows != [("existing", 1, 0, 0, 1, 0), ("new", 3, 1, 1, 0, 1)]:
            raise RuntimeError(f"Incorrect join coverage across effective dates: {rows}")
        print("Passed join coverage and validity boundary checks")
        check_enrichment_cache(root)
        check_renamed_trigger(root)
        check_generated_dive(root, env)
        check_blueprint(root)


if __name__ == "__main__":
    main()
