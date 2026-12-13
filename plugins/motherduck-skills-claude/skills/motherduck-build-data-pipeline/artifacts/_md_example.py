"""Shared example runtime. Edit scripts/_lib/motherduck_artifact_utils.py and run sync_all_plugins.py."""

from __future__ import annotations

import os
import re
import uuid
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from typing import Iterator

import duckdb


def example_user_agent() -> str:
    def label(key: str) -> str:
        value = os.environ.get("MOTHERDUCK_AGENT_" + key, "")
        return re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-._") or "unknown"

    harness, llm = label("HARNESS"), label("LLM")
    return f"agent-skills/3.5.0(harness-{harness};llm-{llm})"


def quote_ident(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def sanitize_identifier(value: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", value.lower()).strip("_") or "artifact"


@dataclass
class ArtifactSession:
    conn: duckdb.DuckDBPyConnection
    mode: str
    databases: dict[str, str]
    user_agent: str

    def database_name(self, key: str) -> str:
        return self.databases[key]

    def table(self, database_key: str, schema: str, table: str) -> str:
        return ".".join(map(quote_ident, [self.databases[database_key], schema, table]))

    def describe(self) -> dict[str, object]:
        return {"mode": self.mode, "databases": self.databases, "user_agent": self.user_agent}

    def insert_fixture(self, table: str, rows: list[tuple]) -> None:
        """One parameterized statement per small fixture. Use Parquet for large batches."""
        group = "(" + ", ".join("?" for _ in rows[0]) + ")"
        placeholders = ", ".join(group for _ in rows)
        self.conn.execute(f"INSERT INTO {table} VALUES {placeholders}", [v for row in rows for v in row])


@contextmanager
def artifact_session(*, slug: str, database_keys: list[str], user_agent: str | None = None) -> Iterator[ArtifactSession]:
    """Run offline unless explicitly opted in. Drop only databases this call created."""
    tag = user_agent or example_user_agent()
    live = os.environ.get("MOTHERDUCK_ARTIFACT_USE_MOTHERDUCK", "").strip().lower() in {"1", "true", "yes", "on"}
    names = {key: sanitize_identifier(key) for key in database_keys}
    with ExitStack() as cleanup:
        if live:
            token = os.environ.get("MOTHERDUCK_TOKEN")
            if not token:
                raise RuntimeError("Live examples require MOTHERDUCK_TOKEN")
            conn = duckdb.connect("md:", config={"motherduck_token": token, "custom_user_agent": tag})
            cleanup.callback(conn.close)
            prefix = os.environ.get("MOTHERDUCK_ARTIFACT_PREFIX") or f"tmp_agent_skills_{slug}_{uuid.uuid4().hex[:8]}"
            names = {key: f"{sanitize_identifier(prefix)}_{name}" for key, name in names.items()}
            for name in names.values():
                conn.execute(f"CREATE DATABASE {quote_ident(name)}")
                cleanup.callback(conn.execute, f"DROP DATABASE IF EXISTS {quote_ident(name)}")
        else:
            conn = duckdb.connect()
            cleanup.callback(conn.close)
            for name in names.values():
                conn.execute(f"ATTACH ':memory:' AS {quote_ident(name)}")
        yield ArtifactSession(conn, "motherduck" if live else "local", names, tag)
