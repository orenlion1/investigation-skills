import importlib.util
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / 'scripts/theme_component_flow.py'
EXAMPLE = SKILL / 'assets/component-flow.dot'
CHECKER = SKILL / 'scripts/check_diagram_overlaps.py'
PROFILE = SKILL / 'references/component-flow-profile.md'


class ThemeComponentFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('theme_component_flow', SCRIPT)
        cls.theme = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.theme)

    def test_light_theme_returns_the_source_unchanged(self):
        source = EXAMPLE.read_text(encoding='utf-8')
        self.assertEqual(self.theme.themed(source, 'light'), source)

    def test_dark_theme_changes_colours_only(self):
        source = EXAMPLE.read_text(encoding='utf-8')
        dark = self.theme.themed(source, 'dark')
        colour = self.theme.COLOUR
        self.assertEqual(colour.sub('#', dark), colour.sub('#', source))
        self.assertIn('bgcolor="#0f172a"', dark)
        self.assertNotIn('#ffffff', dark)

    def test_mapping_is_case_insensitive(self):
        self.assertEqual(self.theme.themed('a [color="#F05A28"]', 'dark'), 'a [color="#ff8833"]')

    def test_colour_outside_the_palette_fails_in_both_themes(self):
        for theme in ('light', 'dark'):
            with self.assertRaisesRegex(ValueError, '#123456'):
                self.theme.themed('a [color="#123456"]', theme)

    def test_unknown_theme_fails(self):
        with self.assertRaises(ValueError):
            self.theme.themed('', 'sepia')

    def test_profile_documents_every_palette_pair(self):
        profile = PROFILE.read_text(encoding='utf-8').lower()
        for light, dark in self.theme.PALETTE.items():
            self.assertRegex(profile, re.escape(f'`{light}` | `{dark}`'))

    def test_command_reports_an_unmapped_colour(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'bad.dot'
            source.write_text('digraph { a [color="#123456"]; }', encoding='utf-8')
            result = subprocess.run([sys.executable, str(SCRIPT), str(source), '--theme', 'dark'],
                                    capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('#123456', result.stderr)
        self.assertEqual(result.stdout, '')

    @unittest.skipUnless(shutil.which('dot'), 'Graphviz is not installed')
    def test_example_renders_matching_geometry_and_passes_the_overlap_check(self):
        with tempfile.TemporaryDirectory() as directory:
            outputs = []
            for theme in ('light', 'dark'):
                themed = self.theme.themed(EXAMPLE.read_text(encoding='utf-8'), theme)
                output = Path(directory) / f'component-flow-{theme}.svg'
                subprocess.run(['dot', '-Tsvg', '-o', str(output)], input=themed, text=True,
                               check=True)
                outputs.append(output)
            light, dark = (path.read_text(encoding='utf-8') for path in outputs)
            colour = self.theme.COLOUR
            self.assertEqual(colour.sub('#', light), colour.sub('#', dark))
            self.assertNotEqual(light, dark)
            result = subprocess.run([sys.executable, str(CHECKER), *map(str, outputs)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
