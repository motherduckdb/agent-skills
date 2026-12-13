from __future__ import annotations

import os
import re

import duckdb

if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.append(str(Path(__file__).resolve().parents[1]))

from pipeline.settings import USER_AGENT, load_settings


def cleanup_database() -> None:
    settings = load_settings()
    is_temporary = re.fullmatch(r"tmp_pipeline_(?:[a-f0-9]{8}|[a-f0-9]{32})", settings.database)
    explicitly_allowed = os.environ.get("MOTHERDUCK_PIPELINE_ALLOW_DROP") == "1"
    if not is_temporary and not explicitly_allowed:
        raise RuntimeError(
            "Refusing to drop a non-temporary database. Set "
            "MOTHERDUCK_PIPELINE_ALLOW_DROP=1 only when the target is disposable."
        )

    workspace = duckdb.connect(
        "md:",
        config={
            "motherduck_token": settings.token,
            "custom_user_agent": USER_AGENT,
        },
    )
    try:
        workspace.execute(f'DROP DATABASE IF EXISTS "{settings.database}"')
    finally:
        workspace.close()

    print(f"Dropped MotherDuck database '{settings.database}'.")


if __name__ == "__main__":
    cleanup_database()
