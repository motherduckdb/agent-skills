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
        check_generated_dive(root, env)
        check_blueprint(root)


if __name__ == "__main__":
    main()
