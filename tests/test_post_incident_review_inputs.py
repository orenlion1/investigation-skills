"""Verify that PIR evidence inspection is read-only and revision-bound."""

from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import urlunsplit


HELPER = (Path(__file__).resolve().parents[1] /
          "skills/post-incident-review/scripts/inspect_investigation.py")
SPEC = importlib.util.spec_from_file_location("inspect_investigation", HELPER)
INSPECTOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INSPECTOR)

COMMIT = "1" * 40
REMOTE = urlunsplit(("https", "bitbucket.org", f"/example/reports/src/{COMMIT}/review/REPORT-example.html", "", ""))


class SavedInvestigationTests(unittest.TestCase):
    def test_local_task_keeps_the_exact_report_link(self):
        data = b"## Report\n[Saved report](../reports/REPORT-example-dark.html)\n"
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            task = root / "TASK-example.md"
            task.write_bytes(data)
            result = subprocess.run(
                [sys.executable, str(HELPER), task.name, "--root", str(root)],
                capture_output=True, text=True, check=True,
            )
            snapshot = json.loads(result.stdout)
            self.assertEqual(snapshot["source"], str(task.resolve()))
            self.assertEqual(snapshot["sha256"], sha256(data).hexdigest())
            self.assertEqual(snapshot["links"][0]["target"], "../reports/REPORT-example-dark.html")
            self.assertEqual(task.read_bytes(), data)

    def test_html_keeps_citations_and_figure_caption_without_script(self):
        snapshot = INSPECTOR.inspect_bytes(
            b"""<script>ignored_secret()</script><h1>Findings</h1>
            <figure><img src="figures/cpu.png" alt="CPU">
            <figcaption>Observed during the incident.</figcaption></figure>
            <a href="https://example.invalid/telemetry">Telemetry</a>""",
            "report.html", "report.html",
        )
        self.assertNotIn("ignored_secret", snapshot["text"])
        self.assertIn("Observed during the incident.", snapshot["text"])
        self.assertEqual([link["kind"] for link in snapshot["links"]], ["image", "link"])
        self.assertEqual(snapshot["links"][1]["label"], "Telemetry")

    def test_bitbucket_bytes_are_bound_to_the_resolved_commit(self):
        data = b"<h1>Saved evidence</h1>"
        result = subprocess.run(
            [sys.executable, str(HELPER), REMOTE, "--commit", COMMIT],
            input=data, capture_output=True, check=True,
        )
        snapshot = json.loads(result.stdout)
        self.assertEqual(snapshot["source"], REMOTE)
        self.assertEqual(snapshot["sha256"], sha256(data).hexdigest())
        for address, revision in (
            (REMOTE, "2" * 40),
            (REMOTE.replace(COMMIT, "main"), COMMIT),
            (REMOTE.replace("review/", "review/%2e%2e/"), COMMIT),
        ):
            with self.subTest(address=address):
                with self.assertRaises(ValueError):
                    INSPECTOR.bitbucket_source(address, revision)

    def test_local_symlink_cannot_escape_authorized_root(self):
        with TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            root = workspace / "allowed"
            root.mkdir()
            outside = workspace / "private.md"
            outside.write_text("private")
            (root / "report.md").symlink_to(outside)
            with self.assertRaises(ValueError):
                INSPECTOR.local_artifact("report.md", root)

    def test_oversized_input_fails(self):
        with self.assertRaises(ValueError):
            INSPECTOR.inspect_bytes(b"x" * (INSPECTOR.MAX_BYTES + 1), "report.md", "report.md")
