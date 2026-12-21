import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills/publish-it/scripts'))
try:
    import render_anchored_pdf as anchored
finally:
    sys.path.pop(0)


class AnchoredPdfTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.html = self.root / 'report.html'
        self.html.write_text(
            '<h1>Report</h1><a href="#next-steps">Next steps</a>'
            '<h2 id="next-steps">Next <em>steps</em></h2>'
            '<h2>Evidence</h2><h2>Evidence</h2>', encoding='utf-8'
        )

    def pdf(self, path, *, outline=True, link=True, fragment='next-steps'):
        with pymupdf.open() as report:
            report.new_page()
            report.new_page()
            if outline:
                report.set_toc([[1, 'Report', 1], [2, 'Next steps', 2],
                                [2, 'Evidence', 2], [2, 'Evidence', 2]])
            target = report[1].xref
            report.xref_set_key(report.pdf_catalog(), 'Names',
                                f'<< /Dests << /Names [({fragment}) [{target} 0 R /XYZ 0 800 0]] >> >>')
            if link:
                report[0].insert_link({'kind': pymupdf.LINK_GOTO, 'from': pymupdf.Rect(10, 10, 80, 20),
                                       'page': 1, 'to': pymupdf.Point(0, 42)})
                (annotation,) = report[0].annot_xrefs()
                report.xref_set_key(annotation[0], 'A', f'<< /S /GoTo /D ({fragment}) >>')
            report.save(path)

    def test_exports_verified_pdf_with_private_permissions(self):
        destination = self.root / 'report.pdf'

        def print_pdf(command, **kwargs):
            output = next(arg for arg in command if arg.startswith('--print-to-pdf='))
            self.assertIn('--generate-pdf-document-outline', command)
            self.pdf(Path(output.split('=', 1)[1]))

        with patch.object(anchored.subprocess, 'run', side_effect=print_pdf):
            self.assertEqual(anchored.render(self.html, destination, 'chromium'),
                             {'bookmarks': 4, 'verified_fragments': ['next-steps']})
        self.assertEqual(destination.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(FileExistsError):
            anchored.render(self.html, destination, 'chromium')

    def test_refuses_missing_bookmarks_and_missing_internal_link(self):
        navigation = anchored.source_navigation(self.html)
        for name, options, pattern in (
            ('bad-outline.pdf', {'outline': False}, 'bookmarks'),
            ('bad-link.pdf', {'link': False}, 'internal links to: next-steps'),
        ):
            with self.subTest(name=name):
                path = self.root / name
                self.pdf(path, **options)
                with self.assertRaisesRegex(ValueError, pattern):
                    anchored.verify_pdf(path, navigation)

    def test_verifies_percent_encoded_destination(self):
        self.html.write_text(self.html.read_text(encoding='utf-8')
                             .replace('href="#next-steps"', 'href="#caf%C3%A9"')
                             .replace('id="next-steps"', 'id="café"'), encoding='utf-8')
        path = self.root / 'unicode.pdf'
        self.pdf(path, fragment='caf%C3%A9')
        self.assertEqual(anchored.verify_pdf(path, anchored.source_navigation(self.html)),
                         {'bookmarks': 4, 'verified_fragments': ['café']})

    def test_refuses_duplicate_source_target(self):
        with self.html.open('a', encoding='utf-8') as stream:
            stream.write('<h2 id="next-steps">Another section</h2>')
        with self.assertRaisesRegex(ValueError, 'unique and present: next-steps'):
            anchored.source_navigation(self.html)
