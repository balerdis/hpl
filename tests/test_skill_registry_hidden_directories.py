"""The skill registry never indexes a skill that sits under a hidden directory.

A CLI moves a deleted skill into a dot directory inside the skill root (such as
`.trash/`). A registry row for it would hand a delegator the path of a skill
the person removed.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSET = ROOT / "src" / "hpl" / "adapters" / "opencode" / "assets" / "skill-registry" / "skill_registry.py"


def skill(root: Path, relative: str, name: str) -> None:
    directory = root / relative
    directory.mkdir(parents=True)
    (directory / "SKILL.md").write_text(f"---\nname: {name}\ndescription: The {name} skill\n---\n", encoding="utf-8")


class RegistryHiddenDirectoriesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temporary.name).resolve()
        self.script = self.workspace / "skill_registry.py"
        text = ASSET.read_text(encoding="utf-8").replace("{{display_name}}", "Test").replace("{{program_name}}", "test")
        self.script.write_text(text, encoding="utf-8")
        self.project = self.workspace / "project"
        self.project.mkdir()

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def registry(self, skills: Path) -> str:
        completed = subprocess.run(
            [sys.executable, str(self.script), "--project-root", str(self.project), "--skill-root", str(skills)],
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        return (self.project / ".atl" / "skill-registry.md").read_text(encoding="utf-8")

    def test_a_trashed_skill_is_not_indexed(self) -> None:
        skills = self.workspace / "skills"
        skill(skills, "alpha", "alpha")
        skill(skills, ".trash/1796403443340-abc/removed", "removed")
        text = self.registry(skills)
        self.assertIn("| `alpha` |", text)
        self.assertNotIn("removed", text)

    def test_a_skill_in_a_visible_nested_directory_is_still_indexed(self) -> None:
        skills = self.workspace / "skills"
        skill(skills, "synced/abc/nested", "nested")
        self.assertIn("| `nested` |", self.registry(skills))

    def test_a_skill_root_that_is_itself_hidden_is_scanned(self) -> None:
        skills = self.workspace / ".claude" / "skills"
        skill(skills, "alpha", "alpha")
        self.assertIn("| `alpha` |", self.registry(skills))


if __name__ == "__main__":
    unittest.main()
