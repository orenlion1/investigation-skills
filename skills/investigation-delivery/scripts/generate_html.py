#!/usr/bin/env python3
"""Render report content to HTML without requiring a delivered Markdown artifact."""
import argparse
from datetime import datetime, timezone
import hashlib
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

from markdown_it import MarkdownIt
from markdown_it.token import Token


ANCHOR = re.compile(r'<a\s+(?:id|name)=[\"\']([\w.:-]+)[\"\']\s*>', re.I)
EMPTY_ANCHOR = re.compile(r'<a\s+(?:id|name)=[\"\']([\w.:-]+)[\"\']\s*>\s*</a>', re.I)
HTML_THEMES = ('light', 'dark', 'system')
TIMELINE_HEADING = re.compile(r'(?:.+ )?timeline(?: and interpretation)?')
TIMELINE_TIME = re.compile(r'time(?: \([^)]+\))?|utc(?: in .+)?')
SOURCE_KINDS = {
    'slack': 'human',
    'incident status': 'status',
    'grafana incident': 'status',
    'automated investigation': 'automated',
    'record': 'record',
}
REMEDIATION_COLUMNS = ('remediation', 'what it addresses', 'status')
DARK_STYLE = 'body {color: #eaecf0; background: #101828} a {color: #84caff} pre {background: #1d2939}'
STYLE = '''body {font: 1rem/1.6 system-ui, sans-serif; color: #182230;
background: #fff; max-width: 72rem; margin: auto; padding: 2rem; overflow-wrap: anywhere}
a {color: #165caa} img {max-width: 100%; height: auto}
pre {overflow: auto; padding: 1rem; background: #f2f4f7}
table {border-collapse: collapse; display: block; overflow-x: auto}
th, td {border: 1px solid #98a2b3; padding: .5rem; text-align: left}
blockquote {border-left: .25rem solid #98a2b3; margin-left: 0; padding-left: 1rem}
.report-tabs {display: flex; border-bottom: 1px solid; margin-block: 1rem}
.report-tabs a {padding: .6rem clamp(.3rem, 2vw, 1.3rem); font-weight: 600; text-align: center}
@media screen {
  @supports selector(:has(:target)) {
    .report-panel {display: none}
    main:not(:has(.report-panel :target)) .report-panel.findings,
    .report-panel:has(:target) {display: block}
    main:not(:has(.report-panel :target)) .report-tabs a:first-child,
    main:has(.actions :target) .report-tabs a:nth-child(2),
    main:has(.evidence :target) .report-tabs a:last-child,
    main:has(.findings :target) .report-tabs a:first-child {border-bottom: 3px solid}
  }
}
.remediation-permalink {margin-inline-start: .4em}
tr[id^="remediation-"]:target {outline: 2px solid currentColor; outline-offset: -2px}
.report-content-section {margin-block: 1rem}
.report-content-section > summary {cursor: pointer}
.report-content-section > summary > :is(h2, h3, h4, h5, h6) {display: inline}
.report-content-section > summary > .section-permalink {display: inline; margin: 0; padding-inline-start: 8px; white-space: nowrap}
'''
PRINT_STYLE = ('@media print {body {max-width: none; padding: 0; color: #182230; background: #fff} '
               'pre {white-space: pre-wrap} .report-tabs {display: none} '
               '.report-content-section::details-content {content-visibility: visible}}')
TIMELINE_STYLE = Path(__file__).resolve().parents[2] / 'publish-it/assets/timeline.css'


def mark_source(row, children):
    """Only classify an explicit leading source label. Never infer from links or prose."""
    visible = [t for t in children if t.type != 'text' or t.content.strip()]
    if [t.type for t in visible[:3]] != ['strong_open', 'text', 'strong_close']:
        return
    kind = SOURCE_KINDS.get(visible[1].content.casefold())
    if kind:
        row.attrSet('class', 'timeline-' + kind)
        visible[0].attrSet('class', 'timeline-source')


class FigureHTML(HTMLParser):
    """Allow theme-aware report figures without accepting active HTML or CSS."""
    ATTRIBUTES = {'div': {'class'}, 'picture': set(),
                  'source': {'media', 'srcset', 'type'},
                  'img': {'src', 'alt', 'width', 'height', 'loading'}}
    VOID = {'source', 'img'}

    def __init__(self, theme="system"):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.theme = theme

    def handle_starttag(self, tag, attrs):
        if tag not in self.ATTRIBUTES:
            raise ValueError('unsupported raw HTML element')
        seen = set()
        for name, value in attrs:
            if name not in self.ATTRIBUTES[tag] or name in seen or value is None:
                raise ValueError('unsupported or duplicate figure attribute')
            seen.add(name)
            if name in ('src', 'srcset'):
                # A theme source selects one URL; descriptors/lists require separate support.
                if (not value or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in value)
                        or urlsplit(value).scheme or value.startswith('/')
                        or '\\' in value or ',' in value):
                    raise ValueError('unsupported figure URL')
            if name in ('width', 'height') and not re.fullmatch(r'[1-9][0-9]*', value):
                raise ValueError('figure dimensions must be positive integers')
            if name == 'loading' and value not in ('lazy', 'eager'):
                raise ValueError('unsupported image loading policy')
            if name == 'class' and not re.fullmatch(r'[\w -]+', value):
                raise ValueError('unsupported figure class')
        if tag == 'source' and self.theme != 'system':
            rewritten = []
            for key, value in attrs:
                if key == 'media' and 'prefers-color-scheme' in value.lower():
                    match = re.fullmatch(r'\(prefers-color-scheme:\s*(light|dark)\)', value, re.I)
                    if not match:
                        raise ValueError('fixed themes require a single color-scheme source condition')
                    value = 'all' if match[1].lower() == self.theme else 'not all'
                rewritten.append((key, value))
            attrs = rewritten
        self.parts.append('<' + tag + ''.join(' ' + key + '="' + escape(value, quote=True) + '"'
                                            for key, value in attrs) + '>')

    def handle_endtag(self, tag):
        if tag not in self.ATTRIBUTES or tag in self.VOID:
            raise ValueError('unsupported raw HTML closing element')
        self.parts.append('</' + tag + '>')

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID:
            self.handle_endtag(tag)

    def handle_data(self, data):
        self.parts.append(escape(data))

    def handle_decl(self, decl):
        raise ValueError('raw HTML declarations are unsupported')


def unique_id(slug, anchors):
    identity, suffix = slug, 0
    while identity in anchors:
        suffix += 1
        identity = slug + '-' + str(suffix)
    anchors.add(identity)
    return identity


def link_events(tokens, start, heading_id, anchors, extra_column):
    """Give each timestamp a shareable row link without nesting authored links."""
    number = 0
    for index in range(start, len(tokens)):
        token = tokens[index]
        if token.type == 'tbody_close':
            break
        if token.type != 'tr_open':
            continue
        number += 1
        identity = unique_id(f'{heading_id}-event-{number}', anchors)
        token.attrSet('id', identity)
        # Each table cell is an open/inline/close triple after tr_open.
        mark_source(token, tokens[index + 5].children or [])
        timestamp = tokens[index + 2].children
        if timestamp and all(child.type in ('text', 'code_inline') for child in timestamp):
            link = Token('link_open', 'a', 1)
            link.attrSet('href', '#' + identity)
            timestamp.insert(0, link)
            timestamp.append(Token('link_close', 'a', -1))
        if extra_column == 'limit':
            tokens[index + 7].attrSet('class', 'timeline-limit')
        elif extra_column == 'chart':
            # The third cell follows two open/inline/close triples.
            chart = tokens[index + 8].children or []
            if len(chart) == 1 and chart[0].type == 'image':
                chart.insert(0, Token('timeline_chart_open', 'details', 1))
                chart.append(Token('timeline_chart_close', 'details', -1))


def mark_timelines(tokens, anchors):
    """Style the first table in a named chronology only if its columns describe events."""
    headings = {}
    candidate = None
    for index, token in enumerate(tokens):
        if token.level != 0:
            continue
        if token.type == 'heading_open':
            label = tokens[index + 1].content.strip().lower()
            candidate = (index if token.tag in ('h2', 'h3')
                         and TIMELINE_HEADING.fullmatch(label) else None)
        elif token.type == 'table_open' and candidate is not None:
            labels = []
            for offset in range(index + 1, len(tokens)):
                child = tokens[offset]
                if child.type in ('tbody_open', 'table_close'):
                    break
                if child.type == 'inline':
                    labels.append(child.content.strip())
            headers = [value.casefold() for value in labels]
            if (child.type == 'tbody_open' and len(headers) in (2, 3)
                    and TIMELINE_TIME.fullmatch(headers[0])
                    and headers[1] in ('event', 'observation', 'observed event')
                    and headers[2:] in ([], ['chart'], ['limit'])):
                token.attrSet('class', 'report-timeline')
                token.meta['time_header'] = labels[0]
                headings[candidate] = label
                link_events(tokens, offset + 1, tokens[candidate].attrGet('id'), anchors,
                            extra_column=headers[2] if len(headers) == 3 else None)
            candidate = None
    return headings


def mark_remediations(tokens, anchors):
    """Add permalinks to the ranked action table under Next Steps."""
    in_next_steps = False
    for index, token in enumerate(tokens):
        if token.level != 0:
            continue
        if token.type == 'heading_open' and token.tag == 'h2':
            in_next_steps = tokens[index + 1].content.strip().casefold() == 'next steps'
        if token.type != 'table_open' or not in_next_steps:
            continue
        headers = []
        for offset in range(index + 1, len(tokens)):
            child = tokens[offset]
            if child.type in ('tbody_open', 'table_close'):
                break
            if child.type == 'inline':
                headers.append(child.content.strip().casefold())
        if child.type != 'tbody_open' or tuple(headers) != REMEDIATION_COLUMNS:
            continue
        for row_index in range(offset + 1, len(tokens)):
            row = tokens[row_index]
            if row.type == 'tbody_close':
                break
            if row.type != 'tr_open':
                continue
            cell = tokens[row_index + 2].children or []
            explicit = next(((part, match[1]) for part in cell
                             if (match := EMPTY_ANCHOR.fullmatch(part.meta.get('safe_html', '')))
                             and match[1].startswith('remediation-')), None)
            label = ' '.join(''.join(part.content for part in cell if part.type in
                                     ('text', 'code_inline', 'image')).split())
            if explicit:
                anchor, identity = explicit
                cell.remove(anchor)
            else:
                action = re.sub(r'^p[0-9]+[ .:·—–-]+', '', label.casefold())
                slug = re.sub(r'[^\w]+', '-', action).strip('-') or 'action'
                identity = unique_id('remediation-' + slug, anchors)
            row.attrSet('id', identity)
            if not any(part.type == 'link_open' and part.attrGet('href') == '#' + identity
                       for part in cell):
                link = Token('link_open', 'a', 1)
                link.attrSet('href', '#' + identity)
                link.attrSet('class', 'remediation-permalink')
                link.attrSet('aria-label', 'Link to ' + (label or 'remediation action'))
                mark = Token('text', '', 0)
                mark.content = '#'
                cell.extend((link, mark, Token('link_close', 'a', -1)))
            tokens[row_index + 2].children = cell
        in_next_steps = False


def section_start(tokens, first_section):
    """Keep standalone heading anchors attached to the section they precede."""
    while first_section:
        preceding = tokens[first_section - 1]
        if preceding.type == 'html_block' and EMPTY_ANCHOR.fullmatch(preceding.meta.get('safe_html', '')):
            first_section -= 1
        elif (first_section >= 3 and preceding.type == 'paragraph_close'
              and EMPTY_ANCHOR.fullmatch(tokens[first_section - 2].content)):
            first_section -= 3
        else:
            break
    return first_section


def remove_section_menu(tokens, sections):
    section_links = {'#' + identity for _, identity, _ in sections}
    matches = []
    for index in range(len(tokens) - 5):
        label, links = tokens[index + 1], tokens[index + 4]
        if (tokens[index].type == 'paragraph_open' and tokens[index].level == 0
                and tokens[index + 3].type == 'paragraph_open'
                and label.content == '**In this report**'
                and any(part.type == 'link_open' and part.attrGet('href') in section_links
                        for part in links.children or [])):
            matches.append(index)
    for index in reversed(matches):
        del tokens[index:index + 6]


def markup(value):
    token = Token('html_block', '', 0)
    token.meta['safe_html'] = value
    return token


def report_panels(tokens, anchors):
    """Group complete reports by heading, leaving partial documents readable."""
    headings = [i for i, t in enumerate(tokens)
                if t.type == 'heading_open' and t.level == 0 and t.tag == 'h2']
    labels = [tokens[i + 1].content.strip().casefold() for i in headings]
    if 'key findings' not in labels or 'next steps' not in labels:
        return collapsible_sections(tokens)
    starts = [section_start(tokens, i) for i in headings] + [len(tokens)]
    groups = [tokens[a:b] for a, b in zip(starts, starts[1:])]
    primary = [labels.index(name) for name in ('key findings', 'next steps')]
    ids = [tokens[headings[i]].attrGet('id') for i in primary]
    supporting = [i for i in range(len(groups)) if i not in primary]
    evidence = labels.index('evidence') if 'evidence' in labels else None
    ids.append(tokens[headings[evidence]].attrGet('id') if evidence is not None
               else unique_id('evidence', anchors))
    links = ''.join(f'<a href="#{escape(identity, quote=True)}">{title}</a>'
                    for identity, title in zip(ids, ('Key Findings', 'Next Steps', 'Evidence')))
    result = tokens[:starts[0]] + [markup(f'<nav class="report-tabs" aria-label="Report sections">{links}</nav>')]
    for name, index in zip(('findings', 'actions'), primary):
        result.append(markup(f'<div class="report-panel {name}">'))
        result.extend(collapsible_sections(groups[index], expanded=True))
        result.append(markup('</div>'))
    result.append(markup('<div class="report-panel evidence">'))
    if evidence is None:
        result.append(markup(f'<h2 id="{ids[2]}">Evidence</h2>'))
    else:
        # Keep the Evidence heading visible and fold its level-three supporting sections.
        boundary = headings[evidence] - starts[evidence] + 3
        result.extend(groups[evidence][:boundary])
        result.extend(collapsible_sections(groups[evidence][boundary:], supporting=True))
        supporting.remove(evidence)
    for index in supporting:
        result.extend(collapsible_sections(groups[index], supporting=True))
    return result + [markup('</div>')]


def collapsible_sections(tokens, supporting=False, expanded=None):
    """Nest native disclosures by heading depth without moving explicit anchor aliases."""
    headings = [i for i, t in enumerate(tokens)
                if t.type == 'heading_open' and t.level == 0 and t.tag in ('h2', 'h3', 'h4', 'h5', 'h6')]
    if not headings:
        return tokens
    labels = [tokens[i + 1].content.strip() for i in headings]
    primary = {'key findings', 'next steps'}
    fallback = not supporting and not any(label.casefold() in primary for label in labels)
    result = []
    stack = []
    cursor = 0
    for offset, index in enumerate(headings):
        start = section_start(tokens, index)
        result.extend(tokens[cursor:start])
        depth = int(tokens[index].tag[1])
        while stack and stack[-1] >= depth:
            result.append(markup('</div></details>\n'))
            stack.pop()
        stack.append(depth)
        label = labels[offset]
        is_open = expanded if expanded is not None else (
            len(stack) > 1 or (not supporting and (label.casefold() in primary or (fallback and offset == 0))))
        state = ' open' if is_open else ''
        target = escape(tokens[index].attrs.pop('id'), quote=True)
        result.append(markup(f'<details class="report-content-section"{state}><summary>'))
        # Keep the heading close and permalink adjacent without a rendered space.
        tokens[index + 2].block = False
        result.extend(tokens[index:index + 3])
        # Fragments inside the content reveal every enclosing disclosure in the browser.
        result.append(markup(f'<a class="section-permalink" href="#{target}" '
                             f'aria-label="Link to {escape(label, quote=True)}">&#8288;#</a>'
                             f'</summary>\n<div id="{target}">\n'))
        result.extend(tokens[start:index])
        cursor = index + 3
    result.extend(tokens[cursor:])
    result.append(markup('</div></details>\n' * len(stack)))
    return result


def render(content, title, theme="system"):
    """Keep authored links and safe evidence anchors; reject unsupported raw HTML."""
    if theme not in HTML_THEMES:
        raise ValueError('unsupported HTML theme')
    parser = MarkdownIt('commonmark', {'html': True}).enable(['table', 'strikethrough'])
    anchors = set()

    def raw_html(tokens, index, options, env):
        raw = tokens[index].content.strip()
        match = EMPTY_ANCHOR.fullmatch(raw) or ANCHOR.fullmatch(raw)
        if match:
            identity = match[1]
            if identity in anchors:
                raise ValueError('duplicate explicit HTML anchor')
            anchors.add(identity)
            return '<a id="' + escape(identity, quote=True) + '"></a>'
        if raw.lower() == '</a>':
            return ''
        if raw.startswith('<!--') and raw.endswith('-->'):
            return ''
        if raw.lower() in ('<br>', '<br/>', '<br />', '<hr>', '<hr/>', '<hr />'):
            return raw.lower()
        figure = FigureHTML(theme)
        figure.feed(raw)
        figure.close()
        return ''.join(figure.parts)

    parser.renderer.rules['html_inline'] = raw_html
    parser.renderer.rules['html_block'] = raw_html
    # A saved report may carry the old metadata line. Never rewrite evidence or code blocks.
    tokens = parser.parse(content)
    for i, token in enumerate(tokens):
        if token.type == 'heading_open' and token.tag != 'h1':
            break
        if token.type != 'paragraph_open' or token.level:
            continue
        inline = tokens[i + 1]
        fields = re.split(r'[ \t]+[|·][ \t]+', inline.content)
        kept = [field for field in fields if not re.fullmatch(
            r'(?:Original report took|Report processing duration:) [\d.hms ]+(?:seconds)?'
            r'|Token count unavailable|Total recorded tokens: unavailable', field, re.I)]
        if len(fields) > 1 and len(kept) < len(fields):
            if not any(field.startswith('Last Updated ') for field in kept):
                now = datetime.now(timezone.utc)
                kept.append(f'Last Updated {now:%B} {now.day}, {now.year}')
            inline.content = ' | '.join(kept)
            inline.children = parser.parseInline(inline.content)[0].children
    # Validate raw HTML and reserve explicit IDs before assigning heading IDs.
    for token in tokens:
        for child in [token] + (token.children or []):
            if child.type == 'image':
                src = child.attrGet('src') or ''
                if urlsplit(src).scheme or src.startswith('/') or '\\' in src:
                    raise ValueError('report images require a local relative path')
            if child.type in ('html_inline', 'html_block'):
                child.meta['safe_html'] = raw_html([child], 0, {}, {})
    parser.renderer.rules['html_inline'] = lambda ts, i, opts, env: ts[i].meta['safe_html']
    parser.renderer.rules['html_block'] = parser.renderer.rules['html_inline']
    sections = []
    for index, token in enumerate(tokens):
        if token.type == 'heading_open':
            children = tokens[index + 1].children or []
            label = ''.join(child.content for child in children
                            if child.type in ('text', 'code_inline', 'image'))
            slug = re.sub(r'[^\w\- ]', '', label.lower()).replace(' ', '-') or 'section'
            identity = unique_id(slug, anchors)
            token.attrSet('id', identity)
            if token.level == 0 and token.tag in ('h2', 'h3') and label.strip():
                sections.append((index, identity, label.strip()))
    timelines = mark_timelines(tokens, anchors)
    mark_remediations(tokens, anchors)
    renderer = parser.renderer

    def table_open(ts, i, options, env):
        opening = renderer.renderToken(ts, i, options, env)
        if 'time_header' not in ts[i].meta:
            return opening
        header = escape(ts[i].meta['time_header'])
        return opening + (f'<caption>{header} · Markers show event order. '
                          'Spacing does not represent elapsed time.</caption>\n')

    renderer.rules['table_open'] = table_open
    renderer.rules['timeline_chart_open'] = lambda *_: (
        '<details class="timeline-chart"><summary>Show chart</summary>')
    renderer.rules['timeline_chart_close'] = lambda *_: '</details>'
    if sections:
        remove_section_menu(tokens, sections)
    body = renderer.render(report_panels(tokens, anchors), parser.options, {})
    style = STYLE
    if theme == 'dark':
        style += DARK_STYLE
    elif theme == 'system':
        style += '@media (prefers-color-scheme: dark) {' + DARK_STYLE + '}'
    style += PRINT_STYLE
    if timelines:
        style += TIMELINE_STYLE.read_text(encoding='utf-8')
    scheme = 'light dark' if theme == 'system' else theme
    return ('<!doctype html>\n<html lang="en" data-theme="' + theme + '"><head><meta charset="utf-8">\n'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src \'self\' data:; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'
            '<meta name="color-scheme" content="' + scheme + '">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<title>' + escape(title) + '</title>\n<style>' + style + '</style>\n'
            '</head><body><main>\n' + body + '</main></body></html>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, help='Optional saved Markdown input; otherwise read stdin')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--title', required=True)
    parser.add_argument('--theme', choices=HTML_THEMES, default='system')
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != '.html':
            raise ValueError('output must have the .html extension')
        if args.source:
            if args.source.is_symlink() or not args.source.is_file():
                raise ValueError('source must be a regular non-symlink file')
            if args.source.resolve().parent != args.output.resolve().parent:
                raise ValueError('saved source and HTML must share a directory to preserve relative links')
            source = args.source.read_bytes()
        else:
            source = sys.stdin.buffer.read()
        document = render(source.decode('utf-8'), args.title, args.theme)
        # Exclusive creation also refuses existing files and dangling symlinks.
        with open(args.output, 'x', encoding='utf-8', opener=lambda path, flags: os.open(path, flags, 0o600)) as handle:
            handle.write(document)
        saved = args.output.read_bytes()
        print(json.dumps({'output': str(args.output), 'theme': args.theme, 'source_sha256': hashlib.sha256(source).hexdigest(),
                          'html_sha256': hashlib.sha256(saved).hexdigest(), 'bytes': len(saved)}))
    except (OSError, UnicodeError, ValueError) as error:
        print('error: ' + str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
