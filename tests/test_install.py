"""Run from the repo root: python3 -m unittest discover tests"""
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import install  # noqa: E402

BASE = {"projectName": "Demo", "projectKey": "DEMO", "jiraSite": "demo.atlassian.net", "checks": ["make test"]}
FINAL = {"column": "Staging", "where": "staging"}


class ProjectTest(unittest.TestCase):
    def setUp(self):
        self.project = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.project)

    def run_install(self, force=False, **changes):
        return install.install(self.project, install.check({**install.DEFAULTS, **BASE, **changes}), force=force)

    def read(self, name):
        return (self.project / name).read_text(encoding="utf-8")

    def files(self):
        return [p for p in self.project.rglob("*") if p.is_file() and ".git" not in p.parts]


class InstallTest(ProjectTest):
    def test_every_token_is_filled_in(self):
        for final in (None, FINAL):
            self.run_install(force=True, finalTest=final, addons=list(install.ADDONS))
            for path in self.files():
                self.assertNotIn("@@", path.read_text(encoding="utf-8"), path)

    def test_relative_links_work(self):
        self.run_install(finalTest=FINAL, addons=list(install.ADDONS))
        for path in self.project.rglob("*.md"):
            for link in re.findall(r"\]\(([^)#\s]+)\)", path.read_text(encoding="utf-8")):
                if "://" not in link:
                    self.assertTrue((path.parent / link).exists(), f"{path.name}: {link}")

    def test_named_tools_exist(self):
        self.run_install(addons=list(install.ADDONS))
        for path in self.files():
            for tool in re.findall(r"tools/claude/[\w/-]+\.(?:sh|py|mjs|json)", path.read_text(encoding="utf-8")):
                self.assertTrue((self.project / tool).exists(), f"{path.name}: {tool}")

    def test_scripts_parse(self):
        self.run_install(addons=list(install.ADDONS))
        for path in self.project.rglob("*.sh"):
            subprocess.run(["bash", "-n", str(path)], check=True)
        for path in self.project.rglob("*.py"):
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
        if shutil.which("node"):
            for path in self.project.rglob("*.mjs"):
                subprocess.run(["node", "--check", str(path)], check=True)

    def test_final_column_only_when_configured(self):
        self.run_install()
        self.assertNotIn("Staging", self.read(".claude/skills/ticket/jira.md"))
        self.run_install(finalTest=FINAL)
        self.assertIn('"In Review", "Staging")', self.read(".claude/skills/ticket/jira.md"))

    def test_project_files_are_kept(self):
        (self.project / "CLAUDE.md").write_text("# Mine\n")
        (self.project / ".gitignore").write_text("node_modules\n")
        (self.project / ".claude").mkdir()
        (self.project / ".claude/settings.json").write_text(json.dumps({"model": "opus", "permissions": {"allow": ["Bash(ls:*)"]}}))
        self.run_install()
        self.assertTrue(self.read("CLAUDE.md").startswith("# Mine\n"))
        self.assertIn("node_modules", self.read(".gitignore"))
        settings = json.loads(self.read(".claude/settings.json"))
        self.assertEqual(settings["model"], "opus")
        self.assertIn("Bash(ls:*)", settings["permissions"]["allow"])
        self.assertIn("Bash(git push origin main:*)", settings["permissions"]["deny"])

    def test_second_run_changes_nothing(self):
        self.run_install(addons=["mobile"])
        self.assertEqual(self.run_install(addons=["mobile"]), ([], []))

    def test_edited_file_survives_an_update(self):
        self.run_install()
        name = ".claude/skills/build/SKILL.md"
        (self.project / name).write_text("mine")
        _, kept = self.run_install(projectKey="OTHER")
        self.assertEqual(kept, [name])
        self.assertEqual(self.read(name), "mine")
        self.assertIn("OTHER-n", self.read(".claude/skills/ticket/SKILL.md"))
        self.run_install(force=True)
        self.assertNotEqual(self.read(name), "mine")

    def test_mobile_brings_unity_and_its_column(self):
        config = install.check({**install.DEFAULTS, **BASE, "addons": ["mobile"]})
        self.assertEqual(config["addons"], ["unity", "mobile"])
        self.assertEqual(config["finalTest"]["column"], "Mobile Test")

    def test_same_branch_is_refused(self):
        with self.assertRaises(SystemExit):
            self.run_install(workingBranch="main")


class ToolsTest(ProjectTest):
    """The installed tools, run in a real git folder."""

    def setUp(self):
        super().setUp()
        self.run_install(finalTest=FINAL)
        subprocess.run(["git", "init", "-q", "-b", "develop"], cwd=self.project, check=True)

    def tool(self, *command):
        return subprocess.run(command, cwd=self.project, capture_output=True, text=True)

    def test_lock(self):
        self.assertEqual(self.tool("tools/claude/lock.sh", "acquire", "DEMO-1").returncode, 0)
        self.assertEqual(self.tool("tools/claude/lock.sh", "acquire", "DEMO-2").returncode, 1)
        self.assertEqual(self.tool("tools/claude/lock.sh", "release", "DEMO-1").returncode, 0)
        self.assertEqual(self.tool("tools/claude/lock.sh", "status").stdout.strip(), "free")

    def test_jira_copy(self):
        fields = {"summary": "First", "status": {"name": "Staging"}, "issuetype": {"name": "Task"}, "description": "## Goal"}
        (self.project / "page.json").write_text(json.dumps({"issues": [{"key": "DEMO-1", "fields": fields}]}))
        run = self.tool(sys.executable, "-I", "tools/claude/jira_sync.py", "page.json", "docs/jira", "all")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("Needs you (1)", self.read("docs/jira/README.md"))

    def test_model_check(self):
        self.run_install(finalTest=FINAL, addons=["make-models"])
        for count, code in ((1200, 0), (1201, 1)):
            doc = {"nodes": [{"mesh": 0}], "meshes": [{"primitives": [{"indices": 0, "attributes": {}}]}], "accessors": [{"count": count * 3}]}
            text = json.dumps(doc).encode()
            (self.project / "a.glb").write_bytes(b"glTF" + bytes(8) + struct.pack("<I", len(text)) + b"JSON" + text)
            run = self.tool(sys.executable, "tools/claude/models/check_model.py", "close_prop", "a.glb")
            self.assertEqual(run.returncode, code, run.stdout + run.stderr)

    def test_unity_tests_try_again_after_a_crash(self):
        self.run_install(finalTest=FINAL, addons=["unity"])
        (self.project / "ProjectSettings").mkdir()
        (self.project / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 6000.0.0f1\n")
        fake = self.project / "fake-unity"
        fake.write_text("""#!/usr/bin/env bash
echo "$@" >> calls
while [[ $# -gt 0 ]]; do [[ "$1" == -testResults ]] && out="$2"; [[ "$1" == -logFile ]] && log="$2"; shift; done
echo log > "$log"
[[ $(wc -l < calls) -ge 2 ]] || exit 1
echo '<test-run total="2" passed="1" failed="1"><test-case fullname="A.B" result="Failed">' > "$out"; exit 2
""")
        fake.chmod(0o755)
        run = subprocess.run(["tools/claude/unity.sh", "test", "PlayMode", "Flow"], cwd=self.project, capture_output=True, text=True,
                             env={**os.environ, "UNITY_EDITOR": str(fake)})
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn('failed="1"', run.stdout)
        self.assertIn('fullname="A.B"', run.stdout)
        self.assertIn("-testCategory Flow", self.read("calls"))

    @unittest.skipUnless(shutil.which("node"), "needs Node")
    def test_day_page(self):
        self.tool("git", "add", "-A")
        self.tool("git", "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "feat: x [DEMO-1]")
        facts = self.tool("node", "tools/claude/eod_day.mjs", "facts")
        self.assertEqual(json.loads(facts.stdout)["commits"][0]["ticket"], "DEMO-1", facts.stderr)
        (self.project / "board.tsv").write_text("DEMO-1\tStaging\tHigh\tFirst\n")
        notes = {"headline": "Good", "did": ["x (DEMO-1)"], "needsOwner": [], "next": [], "moved": ["DEMO-1"], "message": "Hi"}
        (self.project / "notes.json").write_text(json.dumps(notes))
        page = self.tool("node", "tools/claude/eod_day.mjs", "page", "notes.json", "board.tsv", "2026-01-02")
        self.assertEqual(page.returncode, 0, page.stderr)
        self.assertIn("https://demo.atlassian.net/browse/DEMO-1", self.read("docs/daily/2026-01-02.html"))


if __name__ == "__main__":
    unittest.main()
