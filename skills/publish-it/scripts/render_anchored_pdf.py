#!/usr/bin/env python3
"""Print verified local report HTML with PDF bookmarks and check its section links."""

import argparse
from collections import Counter
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.parse import unquote

from check_reference_links import MAX_ARTIFACT_BYTES, MAX_PDF_LINKS, MAX_PDF_PAGES


HEADINGS = {'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}


def normalize(text):
    return ' '.join(text.split())


class ReportNavigation(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.heading_text = None
        self.headings = []
        self.ids = Counter()
        self.fragments = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        target = attrs.get('id') or (attrs.get('name') if tag == 'a' else None)
        if target:
            self.ids[target] += 1
        if tag in HEADINGS:
            self.heading_text = []
        href = attrs.get('href') or ''
        if tag == 'a' and href.startswith('#') and href != '#':
            self.fragments.add(unquote(href[1:]))

    def handle_data(self, text):
        if self.heading_text is not None:
            self.heading_text.append(text)

    def handle_endtag(self, tag):
        if tag in HEADINGS and self.heading_text is not None:
            title = normalize(''.join(self.heading_text))
            if title:
                self.headings.append(title)
            self.heading_text = None


def source_navigation(source):
    if source.stat().st_size > MAX_ARTIFACT_BYTES:
        raise ValueError('HTML exceeds the input size limit')
    navigation = ReportNavigation()
    navigation.feed(source.read_text(encoding='utf-8'))
    navigation.close()
    if not navigation.headings:
        raise ValueError('report HTML must contain at least one heading')
    invalid = sorted(fragment for fragment in navigation.fragments if navigation.ids[fragment] != 1)
    if invalid:
        raise ValueError('HTML fragment targets must be unique and present: ' + ', '.join(invalid))
    return navigation


def verify_pdf(path, navigation):
    import pymupdf

    if path.stat().st_size > MAX_ARTIFACT_BYTES:
        raise ValueError('PDF exceeds the output size limit')
    with pymupdf.open(path) as report:
        if not report.is_pdf or report.needs_pass or not 0 < report.page_count <= MAX_PDF_PAGES:
            raise ValueError('expected an unencrypted PDF within the page limit')
        outline = report.get_toc()
        if ([normalize(entry[1]) for entry in outline] != navigation.headings
                or any(not 1 <= entry[2] <= report.page_count for entry in outline)):
            raise ValueError('PDF bookmarks do not match the report headings in order')

        names = report.resolve_names()
        linked = set()
        count = 0
        for page in report:
            for link in page.get_links():
                count += 1
                if count > MAX_PDF_LINKS:
                    raise ValueError('PDF exceeds the link limit')
                name = link.get('nameddest')
                if name and link['kind'] == pymupdf.LINK_NAMED and name in names:
                    target_page = names[name]['page']
                    if 0 <= target_page < report.page_count and target_page == link.get('page'):
                        # Chromium records URL-encoded fragment names in the PDF.
                        linked.add(unquote(name))
        missing = sorted(navigation.fragments - linked)
        if missing:
            raise ValueError('PDF is missing internal links to: ' + ', '.join(missing))
    return {'bookmarks': len(outline), 'verified_fragments': sorted(navigation.fragments)}


def render(source, destination, browser):
    source = source.resolve(strict=True)
    if not source.is_file() or source.suffix.lower() not in {'.htm', '.html'}:
        raise ValueError('expected a local HTML report')
    if destination.suffix.lower() != '.pdf':
        raise ValueError('output path must end in .pdf')
    if os.path.lexists(destination):
        raise FileExistsError(f'PDF output already exists: {destination}')

    navigation = source_navigation(source)
    with tempfile.TemporaryDirectory(prefix='.report-pdf-', dir=destination.parent) as directory:
        scratch = Path(directory).absolute()
        rendered = scratch / 'report.pdf'
        command = [
            browser, '--headless', '--no-pdf-header-footer', '--generate-pdf-document-outline',
            '--disable-extensions', '--disable-background-networking',
            f'--user-data-dir={scratch / "profile"}', f'--print-to-pdf={rendered}',
            source.as_uri(),
        ]
        with (scratch / 'browser.log').open('wb') as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=90)
        receipt = verify_pdf(rendered, navigation)
        rendered.chmod(0o600)
        os.link(rendered, destination)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('html', type=Path, help='verified standalone report HTML, including temporary print HTML')
    parser.add_argument('pdf', type=Path, help='new PDF output path')
    parser.add_argument('--browser', required=True, help='path or command name of an installed Chromium browser')
    args = parser.parse_args()
    browser = shutil.which(args.browser)
    if browser is None:
        parser.error('the selected Chromium browser executable was not found')
    try:
        receipt = render(args.html, args.pdf, browser)
    except (OSError, ValueError, ImportError, subprocess.SubprocessError) as error:
        parser.exit(1, f'PDF anchoring failed: {error}\n')
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
