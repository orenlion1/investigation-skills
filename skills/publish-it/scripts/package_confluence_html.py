#!/usr/bin/env python3
"""Package verified HTML with embedded raster figures for Confluence download.

This prepares a local attachment; it does not upload or compose native Confluence media.
"""
import argparse
import base64
import hashlib
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit


RENDERER_CSP = "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"
PORTABLE_CSP = RENDERER_CSP.replace("img-src 'self' data:", "img-src data:")
# SHA-256 of the reviewed light, dark and system stylesheets, with and without timelines.
STYLESHEETS = {
    # Fixed inline permalink spacing, all themes with and without timelines.
    '9788f51af256dbef57664f2c09e2f501bc89ee806eb9492423f10b9b69ea7f27',
    'f159b01d91766a857e3d021c235525755ba5ae74c1e91eb1ecd99f5b2a04f194',
    'be6614f1a1d963b4415d41289548f977a043bef91a7914a0e0c6365f466a1a81',
    '95180814fa36f27709b5d8a0fea170cc8d443f69ae48d113de2cf218b6d3a96d',
    '8fc8e565df3d80392545866eccb5c62f0b014aea3a51a29eaea60621987b1bbb',
    '56a9f814ed582446c48f9b13d55611e95fade1115dd36b129f01147e843fa10b',
    # Fragment tabs, with and without timeline styles.
    '57f4722f182d70056e133c835e39d6dddfde5d327cd22cb262ce2028a2208b8c',
    '6b5a6f667d1f51f41e444d5564552f9a52da9d53e4e3b421f1ee36b8cdd20db8',
    '182d743d69c4caac3327efc8e9ad6c22cef0ac6396f20d2101ed8feaec0b615c',
    'be770a12bf363ed00032d8558ecf6a38605b8724dd5859253c693f7a65565b37',
    '2634dc3e3c2d6c838c4a2dae52cd125a1028181b64aec7e11ba143c527a37808',
    '6b82a0e16f4d4191eeae821d445051ccb8e6110542f7d9fc31c7bb29e77529d1',
    'c60b6abc40df06f3021d5c2d1359ffb5fee09d07d74d66bd410c57ebae0c41bd',
    'd935a7465105ddcb0fa065516503149abc2671c9b586811acf23023126fafd14',
    '4ed32002510d9a12f511f94a52b4089a328176b9a49e5cd2b713edc448ec299e',
    '134d4a2557dc8f53cedae8c8ac73f00a1bfc71ebec3a6a157d5e342ea717d15e',
    '189459410f28cd1706a5c70f83c0278ab0611013e66acb2d5ae116f62e22dff5',
    '1d7f4a5d0bf0196983735da21fe08acd736395d5452d9c83fba600d759cdcb08',
    # Shared timeline stylesheet. Retain earlier exports above.
    '175d975b5e802b0a96fa9f32e590c99920f86c1ef371065c788da2d011a54e0b',
    'b423f207a4c4f28bc634d65e401b99041fcb55f1468217e1544f5a865cc9f49e',
    '9e6f019e59e00756519a5040a529e422c1f7d9e7a211553a96a268694e65d151',
    # Compact contents and remediation permalinks.
    '04779cbde7a266843352595292e54240528ea0fa73959379fc788bd3ec67dfae',
    '82179dad77e58080f42518bf114f9b6f5ec5c102b9bf9fd3fc72c498e43fcf60',
    'c5904bbb551649b4b68ffa29e3c9388d1480d909471e21a222999be9cb64d776',
    '16d7bfd448529e1f484f51af70526ffbd053997250298067eb96135994a08a4f',
    'cc60440d8dedad3f4e98b77bb8678b759d17737c41d6e8ca4b0637413ce740ea',
    '665f76faf42112a1d1780f5a7dbd45de61c1da617a99783d34491495d912edc0',
    # Independently collapsible report sections, expanded for print.
    '24ae85f557f45cbc4e7e1123b8f6e3c67cfe4cd9d82435c130efea07123acdeb',
    '84a34203cd822044e7a22436487196aac2bc965e41fcd7b0efe7af2a9abf3b29',
    '16ec510993465c22e0f92e817839a3b498f72796188521149adb468b4452bd6a',
    '6a10dbadf947e700d4b5b4ac426bcfbd0963c67ee18ad92deb5d78c58d713818',
    'baebc63db75c2a68f1a366bc3b8293cfa3897bd7c811adf3c35dd77cc2d52808',
    '638de9d5dcfd0c452064b9e4bfa6c5c9170c2baedadbef6d4aa9a13e6a77ee2d',
}

MAX_SOURCE_BYTES = 32 * 1024 * 1024
MAX_PACKAGE_BYTES = 64 * 1024 * 1024
MAX_HTML_PARTS = 200_000
MAX_IMAGE_BYTES = 20 * 1024 * 1024
# Deliberately limited to semantic report markup and embedded raster pictures.
REPORT_TAGS = set(('html head meta title style body main h1 h2 h3 h4 h5 h6 p a '
                   'strong em s del code pre blockquote ul ol li table caption thead tbody '
                   'tr th td colgroup col div nav picture source img details summary br hr').split())
GLOBAL_ATTRIBUTES = {'id', 'class', 'title', 'lang'}
TAG_ATTRIBUTES = {
    'html': {'data-theme'}, 'meta': {'charset', 'name', 'content'},
    'a': {'href', 'name', 'aria-label'}, 'nav': {'aria-label'}, 'details': {'open'}, 'ol': {'start'}, 'col': {'style'},
    'th': {'style', 'colspan', 'rowspan'}, 'td': {'style', 'colspan', 'rowspan'},
    'img': {'src', 'alt', 'width', 'height', 'loading'},
    'source': {'media', 'srcset', 'type'},
}


def image_type(data):
    for magic, mime in ((b'\x89PNG\r\n\x1a\n', 'image/png'), (b'\xff\xd8\xff', 'image/jpeg'),
                        (b'GIF87a', 'image/gif'), (b'GIF89a', 'image/gif')):
        if data.startswith(magic):
            return mime
    if data.startswith(b'RIFF') and data[8:12] == b'WEBP':
        return 'image/webp'
    raise ValueError('figure must be PNG, JPEG, GIF or WebP; render other formats first')


class PackageHTML(HTMLParser):
    def __init__(self, source, roots):
        super().__init__(convert_charrefs=False)
        self.source, self.roots = source, roots
        self.parts, self.images, self.local_links = [], {}, []
        self.output_bytes = 0
        self.theme, self.in_style = None, False
        self.root_end = None
        self.head_start = None

    def append(self, part):
        self.output_bytes += len(part.encode('utf-8'))
        if self.output_bytes > MAX_PACKAGE_BYTES or len(self.parts) >= MAX_HTML_PARTS:
            raise ValueError('HTML exceeds the package processing budget')
        self.parts.append(part)

    def embed(self, value):
        if value.startswith('data:'):
            match = re.fullmatch(r'data:(image/(?:png|jpeg|gif|webp));base64,([A-Za-z0-9+/=]+)', value)
            if not match or len(value) > MAX_IMAGE_BYTES * 2:
                raise ValueError('unsupported embedded figure')
            data = base64.b64decode(match[2], validate=True)
            if image_type(data) != match[1] or len(data) > MAX_IMAGE_BYTES:
                raise ValueError('invalid embedded figure')
            return value
        url = urlsplit(value)
        if url.scheme or url.netloc or url.query or url.fragment:
            raise ValueError('figure must name an approved local file; remote images are not fetched')
        path = (self.source.parent / unquote(url.path)).resolve(strict=True)
        if not any(path.is_relative_to(root) for root in self.roots):
            raise ValueError('figure escapes approved asset roots')
        if not path.is_file() or path.stat().st_size > MAX_IMAGE_BYTES:
            raise ValueError('figure is not a bounded regular file')
        with path.open('rb') as handle:
            data = handle.read(MAX_IMAGE_BYTES + 1)
        if len(data) > MAX_IMAGE_BYTES:
            raise ValueError('figure exceeds size limit')
        mime = image_type(data)
        self.images[value] = {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data), 'mime': mime}
        return 'data:' + mime + ';base64,' + base64.b64encode(data).decode('ascii')

    def handle_starttag(self, tag, attrs):
        if tag not in REPORT_TAGS:
            raise ValueError('active HTML and external styles are unsupported')
        if len({key for key, _ in attrs}) != len(attrs):
            raise ValueError('duplicate HTML attributes')
        values = dict(attrs)
        if tag == 'meta' and values == {'http-equiv': 'Content-Security-Policy', 'content': RENDERER_CSP}:
            return
        if set(values) - GLOBAL_ATTRIBUTES - TAG_ATTRIBUTES.get(tag, set()):
            raise ValueError('unsupported report HTML attribute')
        if any(key.startswith('on') or key == 'http-equiv' for key in values):
            raise ValueError('active HTML attributes are unsupported')
        if 'style' in values:
            style = values['style'] or ''
            alignment = tag in ('th', 'td') and re.fullmatch(
                r'text-align:\s*(?:left|right|center|start|end);?', style, re.I)
            width = re.fullmatch(r'width:\s*([0-9]+(?:\.[0-9]+)?)%;?', style, re.I) if tag == 'col' else None
            if not alignment and not (width and 0 < float(width[1]) <= 100):
                raise ValueError('only table-cell alignment and bounded percentage column widths are supported')
        if tag == 'html':
            if self.theme is not None or any(part.strip().lower() not in ('', '<!doctype html>') for part in self.parts):
                raise ValueError('expected a single report root')
            self.theme = values.get('data-theme')
        if tag == 'style':
            self.in_style = True
        for key in ('href', 'src'):
            if key in values and not (tag == 'img' and key == 'src'):
                value = values[key] or ''
                if (any(ord(c) < 32 for c in value)
                        or urlsplit(value).scheme.lower() not in ('', 'http', 'https', 'mailto')):
                    raise ValueError('unsupported URL scheme')
        if tag == 'a' and values.get('href'):
            target = urlsplit(values['href'])
            if not target.scheme and not target.netloc and target.path:
                self.local_links.append(values['href'])
        key = 'src' if tag == 'img' else 'srcset' if tag == 'source' else None
        if key:
            if not values.get(key):
                raise ValueError('figure is missing its image URL')
            values[key] = self.embed(values[key])
            self.append('<' + tag + ''.join(' ' + name + ('="' + escape(value, quote=True) + '"'
                               if value is not None else '') for name, value in values.items()) + '>')
        else:
            self.append(self.get_starttag_text())
            if tag == 'html':
                self.root_end = len(self.parts)
            if tag == 'head' and self.head_start is None:
                if self.root_end is None or any(p.strip() for p in self.parts[self.root_end:-1]):
                    raise ValueError('report head must immediately follow the root')
                self.head_start = len(self.parts)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in ('img', 'source', 'br', 'hr', 'meta', 'col'):
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag not in REPORT_TAGS:
            raise ValueError('unsupported report HTML closing element')
        if tag == 'style':
            self.in_style = False
        self.append('</' + tag + '>')

    def handle_data(self, data):
        if self.in_style and hashlib.sha256(data.encode()).hexdigest() not in STYLESHEETS:
            raise ValueError('stylesheet must match a reviewed report theme')
        self.append(data)

    def handle_entityref(self, name):
        self.append('&' + name + ';')

    def handle_charref(self, name):
        self.append('&#' + name + ';')

    def handle_decl(self, decl):
        if decl.lower() != 'doctype html':
            raise ValueError('unsupported HTML declaration')
        self.append('<!' + decl + '>')

    def handle_comment(self, data):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--asset-root', type=Path, action='append', required=True)
    args = parser.parse_args()
    try:
        if args.source.is_symlink() or not args.source.is_file():
            raise ValueError('source must be a regular non-symlink HTML file')
        if args.source.suffix.lower() != '.html' or args.output.suffix.lower() != '.html':
            raise ValueError('source and output must use .html')
        roots = [root.resolve(strict=True) for root in args.asset_root]
        if not all(root.is_dir() for root in roots):
            raise ValueError('asset roots must be directories')
        with args.source.open('rb') as handle:
            source = handle.read(MAX_SOURCE_BYTES + 1)
        if len(source) > MAX_SOURCE_BYTES:
            raise ValueError('HTML exceeds the source size limit')
        package = PackageHTML(args.source.resolve(), roots)
        package.feed(source.decode('utf-8'))
        package.close()
        if package.theme not in ('light', 'dark', 'system'):
            raise ValueError('HTML theme metadata is required; verify or generate the selected export first')
        policy = '<meta http-equiv="Content-Security-Policy" content="' + PORTABLE_CSP + '">'
        if package.head_start is None:
            package.parts.insert(package.root_end, '<head>' + policy + '</head>')
        else:
            package.parts.insert(package.head_start, policy)
        if package.output_bytes + len(policy) + (13 if package.head_start is None else 0) > MAX_PACKAGE_BYTES:
            raise ValueError('HTML exceeds the package size limit')
        result = ''.join(package.parts).encode('utf-8')
        with open(args.output, 'xb', opener=lambda path, flags: os.open(path, flags, 0o600)) as handle:
            handle.write(result)
        print(json.dumps({'source': str(args.source), 'output': str(args.output), 'theme': package.theme,
                          'source_sha256': hashlib.sha256(source).hexdigest(),
                          'html_sha256': hashlib.sha256(args.output.read_bytes()).hexdigest(),
                          'embedded_images': package.images,
                          'local_links_requiring_publication_mapping': sorted(set(package.local_links))}))
    except (OSError, UnicodeError, ValueError) as error:
        print('error: ' + str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
