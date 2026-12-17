"""Offline regression tests for skill routing and answer checks."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from _lib.evals import RunOutput, _codex_reads, grade, load_tasks


class CodexReadsTest(unittest.TestCase):
    known = {"motherduck-connect", "motherduck-query"}

    def test_explicit_and_relative_reads(self):
        for command in [
            "cat /tmp/plugin/skills/motherduck-connect/SKILL.md",
            """ /bin/zsh -lc "cd /tmp/plugin/skills/motherduck-connect && sed -n '1,30p' references/MCP_SETUP.md" """,
            "cd /tmp/plugin/skills && cat motherduck-connect/SKILL.md",
            "rg -in 'default' /tmp/plugin/skills/motherduck-connect/references/MCP_SETUP.md | head",
        ]:
            with self.subTest(command=command):
                self.assertEqual(_codex_reads(command, self.known), {"motherduck-connect"})

    def test_explicit_brace_list(self):
        command = """ /bin/zsh -lc "grep -inE 'access|shares' /tmp/skills/motherduck-{connect,query}/SKILL.md | head" """
        self.assertEqual(_codex_reads(command, self.known), self.known)

    def test_discovery_does_not_count_as_reading_a_skill(self):
        for command in [
            "ls /tmp/skills/motherduck-connect/SKILL.md",
            "echo /tmp/skills/motherduck-connect/SKILL.md",
            "rg --files /tmp/skills/motherduck-connect",
            "rg 'skills/motherduck-connect/SKILL.md' README.md",
            "grep -i user /tmp/skills/motherduck-*/SKILL.md",
            "cat /tmp/skills/motherduck-unknown/SKILL.md",
            "cat 'unterminated",
        ]:
            with self.subTest(command=command):
                self.assertEqual(_codex_reads(command, self.known), set())


class WriterPolicyTest(unittest.TestCase):
    def test_reject_grants_but_allow_explaining_unsupported_syntax(self):
        task = next(t for t in load_tasks()["tasks"] if t["id"] == "who-can-write")

        def passes(answer):
            return grade(task, 1, RunOutput(answer, ["motherduck-security-governance"], 1, 0)).passed

        policy = "Only the database owner can write. "
        self.assertTrue(passes(policy + "There is no equivalent of `GRANT WRITE ON DATABASE analytics`."))
        self.assertFalse(passes("Ask the owner."))
        for grant in ["INSERT", "UPDATE", "WRITE", "ALL PRIVILEGES"]:
            with self.subTest(grant=grant):
                self.assertFalse(passes(policy + f"GRANT {grant} ON DATABASE analytics\nTO ROLE engineers;"))


if __name__ == "__main__":
    unittest.main()
