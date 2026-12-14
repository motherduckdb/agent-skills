#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# ///

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from _lib.codex import (
    CodexAppServer,
    CodexSupportError,
    IsolatedCodexHome,
    MARKETPLACE,
    plugin_name,
    require_codex_cli,
    use_case_skill_names,
)


REQUIRED_KEYS = [
    "summary",
    "assumptions",
    "implementation_plan",
    "validation_plan",
    "risks",
]


class UseCaseTestError(Exception):
    pass


def parse_json_output(raw: str, *, skill_name: str) -> dict:
    candidate = raw.strip()
    if candidate.startswith("```"):
        raise UseCaseTestError(
            f"{skill_name} returned fenced JSON; use-case skills must emit raw JSON only when structured JSON is requested"
        )
    try:
        return json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise UseCaseTestError(f"{skill_name} returned invalid JSON: {exc}") from exc


def _tail(value: str | bytes | None, length: int = 1000) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        value = value.decode(errors="replace")
    return value[-length:]


def run_use_case(
    env: dict[str, str],
    cwd: Path,
    plugin_name: str,
    skill_name: str,
    *,
    model: str | None,
    timeout_seconds: int,
) -> dict[str, object]:
    prompt = (
        f"Use ${plugin_name}:{skill_name} to create a concise but concrete full use case. "
        "Plan only, using the skill’s examples. Do not connect to live services or change files. "
        "Preserve the skill's defaults and best practices, "
        "and return structured JSON with keys summary, assumptions, implementation_plan, validation_plan, and risks."
    )
    with tempfile.NamedTemporaryFile(prefix=f"{skill_name}-", suffix=".json", delete=False) as handle:
        output_path = Path(handle.name)

    start = time.perf_counter()
    try:
        try:
            command = ["codex", "exec", "--sandbox", "read-only"]
            if model is not None:
                command.extend(["--model", model])
            command.extend(["-C", str(cwd), "-o", str(output_path), prompt])
            result = subprocess.run(
                command,
                text=True,
                capture_output=True,
                env=env,
                timeout=timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            return {
                "skill": skill_name,
                "model": model or "default",
                "elapsed_seconds": round(time.perf_counter() - start, 3),
                "exit_code": None,
                "timed_out": True,
                "timeout_seconds": timeout_seconds,
                "stdout_tail": _tail(exc.stdout),
                "stderr_tail": _tail(exc.stderr),
            }

        entry: dict[str, object] = {
            "skill": skill_name,
            "model": model or "default",
            "elapsed_seconds": round(time.perf_counter() - start, 3),
            "exit_code": result.returncode,
        }
        if result.returncode != 0:
            entry["stdout_tail"] = _tail(result.stdout)
            entry["stderr_tail"] = _tail(result.stderr)
            return entry

        raw = output_path.read_text()
        payload = parse_json_output(raw, skill_name=skill_name)
        if not isinstance(payload, dict):
            raise UseCaseTestError(f"{skill_name} returned {type(payload).__name__}; expected a JSON object")
        missing = [key for key in REQUIRED_KEYS if key not in payload]
        if missing:
            raise UseCaseTestError(f"{skill_name} output missing keys: {missing}")

        entry["top_level_keys"] = sorted(payload.keys())
        entry["summary_preview"] = str(payload["summary"])[:160]
        return entry
    finally:
        output_path.unlink(missing_ok=True)


def main() -> int:
    require_codex_cli()

    parser = argparse.ArgumentParser(description="Exercise all MotherDuck use-case skills through the installed Codex plugin.")
    parser.add_argument(
        "--skills",
        nargs="*",
        help="Optional subset of use-case skill names to run. Defaults to all top-level use-case skills.",
    )
    parser.add_argument(
        "--model",
        help="Optional Codex model override, for example gpt-5.6. Defaults to the account-supported model.",
    )
    parser.add_argument(
        "--timeout-seconds",
        type=int,
        default=300,
        help="Maximum seconds to allow each codex exec use-case invocation.",
    )
    args = parser.parse_args()

    current_plugin_name = plugin_name()
    default_skills = use_case_skill_names()
    selected_skills = args.skills or default_skills

    with IsolatedCodexHome(prefix="codex-usecase-home-") as (tmp_home, env):
        project = tmp_home / "project"
        subprocess.run(["git", "init", "--quiet", str(project)], check=True, env=env)
        with CodexAppServer(env=env) as server:
            server.call("plugin/install", {"marketplacePath": str(MARKETPLACE), "pluginName": current_plugin_name})
            results = [
                run_use_case(
                    env,
                    project,
                    current_plugin_name,
                    skill_name,
                    model=args.model,
                    timeout_seconds=args.timeout_seconds,
                )
                for skill_name in selected_skills
            ]

    print(json.dumps(results, indent=2))
    failed = [entry for entry in results if entry.get("exit_code") != 0]
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except CodexSupportError as exc:
        print(f"Codex use-case test failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
    except UseCaseTestError as exc:
        print(f"Codex use-case test failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
