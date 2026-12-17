"""Run with python3 skills/post-incident-review/scripts/test_open_task_prompt.py."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("open_task_prompt.sh")


class EditorPromptTests(unittest.TestCase):
    def setUp(self):
        self.workspace = tempfile.TemporaryDirectory(prefix="incident-editor-test-")
        self.addCleanup(self.workspace.cleanup)
        self.root = Path(self.workspace.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.task = self.root / "draft with spaces.md"
        self.task.write_text("original draft\n")
        self.env = {
            key: value
            for key, value in os.environ.items()
            if key not in ("VISUAL", "EDITOR")
        }
        self.env["PATH"] = str(self.bin)
        self.make_editor("uname", 'printf "Linux\\n"')

    def make_editor(self, name, body):
        path = self.bin / name
        path.write_text("#!/bin/bash\nset -euo pipefail\n" + body + "\n")
        path.chmod(0o755)
        return path

    def make_gui_editor(self, name, wait_flag):
        return self.make_editor(
            name,
            f'for argument in "$@"; do\n'
            f'  if [[ "$argument" == "{wait_flag}" ]]; then\n'
            '    printf "saved draft\\n" > "${!#}"\n'
            "    exit 0\n"
            "  fi\n"
            "done\n"
            "exit 0",
        )

    def run_prompt(self, arguments=None, **environment):
        result = subprocess.run(
            ["/bin/bash", str(SCRIPT), *(arguments if arguments is not None else [str(self.task)])],
            env={**self.env, **environment},
            capture_output=True,
            text=True,
            timeout=5,
        )
        return result

    def assert_saved(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.task.read_text(), "saved draft\n")

    def test_visual_code_waits_for_saved_draft_and_takes_precedence(self):
        self.make_gui_editor("code", "--wait")
        self.assert_saved(self.run_prompt(VISUAL="code", EDITOR="missing-editor"))

    def test_editor_absolute_code_path_waits_for_saved_draft(self):
        code = self.make_gui_editor("code", "--wait")
        self.assert_saved(self.run_prompt(EDITOR=str(code)))

    def test_code_family_normalizes_wait_and_reuse_flags_and_preserves_options(self):
        for editor_name in ("code", "code-insiders", "codium"):
            with self.subTest(editor=editor_name):
                arguments_path = self.root / "arguments.txt"
                self.make_editor(
                    editor_name,
                    'printf "%s\\n" "$@" > "$ARGUMENTS_PATH"\n'
                    'printf "saved draft\\n" > "${!#}"',
                )
                result = self.run_prompt(
                    VISUAL=f"{editor_name} -n --new-window -r --reuse-window -w --wait --wait --disable-extensions",
                    ARGUMENTS_PATH=str(arguments_path),
                )
                self.assert_saved(result)
                self.assertEqual(
                    arguments_path.read_text().splitlines(),
                    ["--disable-extensions", "--reuse-window", "--wait", str(self.task)],
                )

    def test_configured_open_waits_for_saved_draft(self):
        opener = self.make_gui_editor("open", "-W")
        self.assert_saved(self.run_prompt(VISUAL=str(opener) + " -t"))

    def test_default_code_waits_for_saved_draft(self):
        self.make_gui_editor("code", "--wait")
        self.assert_saved(self.run_prompt())

    def test_terminal_editor_remains_supported(self):
        editor = self.make_editor("terminal-editor", 'printf "saved draft\\n" > "$1"')
        self.assert_saved(self.run_prompt(EDITOR=str(editor)))

    def test_editor_failure_preserves_draft_and_exit_status(self):
        editor = self.make_editor("failing-editor", "exit 7")
        result = self.run_prompt(VISUAL=str(editor))
        self.assertEqual(result.returncode, 7)
        self.assertEqual(self.task.read_text(), "original draft\n")

    def test_missing_argument_file_or_editor_fails_closed(self):
        cases = [
            ([], 2, "usage:"),
            ([str(self.root / "missing.md")], 1, "does not exist:"),
            ([str(self.task)], 1, "no blocking editor found"),
        ]
        for arguments, code, message in cases:
            with self.subTest(arguments=arguments):
                result = self.run_prompt(arguments)
                self.assertEqual(result.returncode, code)
                self.assertIn(message, result.stderr)
                self.assertEqual(self.task.read_text(), "original draft\n")


if __name__ == "__main__":
    unittest.main()
