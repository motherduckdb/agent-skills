from __future__ import annotations

import struct
from pathlib import Path

from _lib.repo import ROOT, read_json_file


CLAUDE_PACKAGED_PLUGIN = ROOT / "plugins" / "motherduck-skills-claude"
CLAUDE_PACKAGED_PLUGIN_MANIFEST = CLAUDE_PACKAGED_PLUGIN / ".claude-plugin" / "plugin.json"
CLAUDE_PACKAGED_PLUGIN_SKILLS = CLAUDE_PACKAGED_PLUGIN / "skills"

# Limits from https://claude.com/docs/plugins/pre-submission-checklist
DIRECTORY_MAX_FILES = 512
DIRECTORY_MAX_FILE_BYTES = 256 * 1024
DIRECTORY_MIN_README_WORDS = 40
DIRECTORY_ICON_PIXELS = range(512, 2049)
DIRECTORY_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
DIRECTORY_URL_FIELDS = ("documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl")

# All current catalog skills are intended to be directly invokable in Claude.
CLAUDE_SKILL_ARGUMENT_HINTS: dict[str, str] = {
    "motherduck-build-cfa-app": "[app-or-tenant-scenario]",
    "motherduck-build-dashboard": "[dashboard-goal]",
    "motherduck-build-malleable-dive": "[briefing-goal]",
    "motherduck-build-data-pipeline": "[pipeline-goal]",
    "motherduck-cli": "[terminal-task]",
    "motherduck-connect": "[app-or-runtime]",
    "motherduck-create-dive": "[dive-goal]",
    "motherduck-deploy-blueprints": "[package-or-deployment-goal]",
    "motherduck-dive-components": "[component-or-theme-goal]",
    "motherduck-create-flight": "[flight-goal]",
    "motherduck-duckdb-sql": "[syntax-or-error]",
    "motherduck-ducklake": "[storage-scenario]",
    "motherduck-enable-self-serve-analytics": "[team-or-rollout-scenario]",
    "motherduck-explore": "[database-or-workspace]",
    "motherduck-load-data": "[source-and-target]",
    "motherduck-manage-guides": "[context-or-guide-task]",
    "motherduck-migrate-to-motherduck": "[source-system-or-migration-goal]",
    "motherduck-model-data": "[table-or-model-goal]",
    "motherduck-partner-delivery": "[client-delivery-scenario]",
    "motherduck-pricing-roi": "[workload-or-pricing-question]",
    "motherduck-query": "[query-or-task]",
    "motherduck-rest-api": "[admin-api-task]",
    "motherduck-security-governance": "[security-question]",
    "motherduck-share-data": "[database-and-audience]",
}


def inject_argument_hint(skill_name: str, text: str) -> str:
    hint = CLAUDE_SKILL_ARGUMENT_HINTS.get(skill_name)
    if hint is None:
        return text

    if not text.startswith("---\n"):
        return text

    end = text.find("\n---\n", 4)
    if end == -1:
        return text

    frontmatter = text[4:end].splitlines()
    rewritten: list[str] = []
    inserted = False
    for line in frontmatter:
        if line.startswith("argument-hint:"):
            rewritten.append(f"argument-hint: {hint}")
            inserted = True
            continue
        rewritten.append(line)
        if line.startswith("description:") and not inserted:
            rewritten.append(f"argument-hint: {hint}")
            inserted = True

    if not inserted:
        rewritten.append(f"argument-hint: {hint}")

    return "---\n" + "\n".join(rewritten) + "\n---\n" + text[end + 5 :]


def directory_problems(skills: list[str]) -> list[str]:
    """Return what would block or hold the package in Anthropic's plugin directory."""
    problems: list[str] = []
    manifest = read_json_file(CLAUDE_PACKAGED_PLUGIN_MANIFEST)

    readme = CLAUDE_PACKAGED_PLUGIN / "README.md"
    readme_text = readme.read_text() if readme.exists() else ""
    prose = "".join(readme_text.split("```")[::2])
    if len(prose.split()) < DIRECTORY_MIN_README_WORDS:
        problems.append(f"README.md needs at least {DIRECTORY_MIN_README_WORDS} words outside code blocks")
    missing_skills = [name for name in skills if f"| `{name}` |" not in readme_text]
    if missing_skills:
        problems.append("README.md skill table is missing: " + ", ".join(missing_skills))

    license_file = CLAUDE_PACKAGED_PLUGIN / "LICENSE"
    if not license_file.exists() or license_file.read_bytes() != (ROOT / "LICENSE").read_bytes():
        problems.append("LICENSE must match the repository LICENSE")

    for field in DIRECTORY_URL_FIELDS:
        if not str(manifest.get(field, "")).startswith("https://"):
            problems.append(f"plugin.json {field} must be an https:// URL")

    icon = CLAUDE_PACKAGED_PLUGIN / str(manifest.get("icon", ""))
    header = icon.read_bytes()[:24] if icon.is_file() else b""
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        problems.append("plugin.json icon must point to a PNG file")
    else:
        width, height = struct.unpack(">II", header[16:24])
        if width != height or width not in DIRECTORY_ICON_PIXELS:
            problems.append(f"icon must be square, 512 to 2048 px per side, found {width}x{height}")

    paths = [path for path in CLAUDE_PACKAGED_PLUGIN.rglob("*") if path.is_symlink() or path.is_file()]
    if len(paths) > DIRECTORY_MAX_FILES:
        problems.append(f"{len(paths)} files exceed the {DIRECTORY_MAX_FILES}-file limit")
    for path in sorted(paths):
        relative_path = path.relative_to(CLAUDE_PACKAGED_PLUGIN)
        if path.is_symlink():
            problems.append(f"{relative_path} is a symbolic link")
        elif path.suffix not in DIRECTORY_IMAGE_SUFFIXES and path.stat().st_size >= DIRECTORY_MAX_FILE_BYTES:
            problems.append(f"{relative_path} is {path.stat().st_size} bytes, the limit is {DIRECTORY_MAX_FILE_BYTES}")
    return problems
