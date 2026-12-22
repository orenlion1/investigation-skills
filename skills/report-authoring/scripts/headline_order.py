"""Compare visible report structure with an independently reviewed evidence ranking."""
from html.parser import HTMLParser
import re


def clean(text):
    return ' '.join(text.split())


class Outline(HTMLParser):
    """Collect headings, text blocks and visual positions, ignoring examples and metadata."""
    void = set('area base br col embed hr img input link meta param source track wbr'.split())
    blocks = set('h1 h2 h3 h4 h5 h6 p div section li figcaption figure article main table nav'.split())

    def __init__(self):
        super().__init__()
        self.events = []
        self.buffer = []
        self.kind = 'text'
        self.skip = 0

    def flush(self):
        text = clean(''.join(self.buffer))
        if text:
            self.events.append((self.kind, text))
        self.kind = 'text'
        self.buffer.clear()

    def handle_data(self, data):
        if not self.skip:
            self.buffer.append(data)

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        style = re.sub(r'\s+', '', attr.get('style') or '').lower()
        classes = set((attr.get('class') or '').split())
        report_disclosure = classes & {'report-content-section', 'report-disclosure'}
        hidden = ('hidden' in attr or 'display:none' in style or 'visibility:hidden' in style
                  or classes & {'report-section-menu', 'report-tabs'}
                  or (tag == 'a' and 'section-permalink' in classes and attr.get('href', '').startswith('#'))
                  or (tag == 'details' and not report_disclosure)
                  or tag in ('head', 'script', 'style', 'pre', 'template', 'noscript'))
        if self.skip or hidden:
            self.skip += tag not in self.void
            return
        if tag == 'br':
            self.buffer.append(' ')
        if tag in self.blocks:
            self.flush()
            self.kind = tag
        if tag == 'nav' or attr.get('role') == 'navigation':
            self.events.append(('nav', ''))
        if tag == 'table':
            self.events.append(('table', ''))
        if (tag == 'img' and (attr.get('src') or '').strip()) or tag in ('svg', 'canvas'):
            self.flush()
            self.events.append(('graphic', ''))
            if tag != 'img':
                self.skip = 1

    def handle_endtag(self, tag):
        if self.skip:
            self.skip -= tag not in self.void
        elif tag in self.blocks:
            self.flush()
            if tag == 'table':
                self.events.append(('table_end', ''))


def pdf_outline(raw):
    """Use page geometry and named destinations to distinguish printed contents from findings."""
    import pymupdf

    events = []
    in_contents = False
    before_findings = True
    with pymupdf.open(stream=raw, filetype='pdf') as document:
        for page in document:
            links = [link['from'] for link in page.get_links() if link['kind'] == pymupdf.LINK_NAMED]
            blocks = []
            for x, y, right, bottom, text, *_ in sorted(page.get_text('blocks'), key=lambda row: (row[1], row[0])):
                text = clean(text)
                if not text:
                    continue
                if before_findings and text == 'In this report':
                    in_contents = True
                    continue
                if in_contents:
                    region = pymupdf.Rect(x, y, right, bottom)
                    if text == 'Supporting sections' or any(region.intersects(link) for link in links):
                        continue
                    in_contents = False
                if text.casefold() == 'key findings':
                    before_findings = False
                blocks.append((y, x, 'pdf', text))
            rectangles = [image['bbox'] for image in page.get_image_info()]
            rectangles.extend(page.cluster_drawings())
            for x, y, right, bottom in rectangles:
                if right - x >= 24 and bottom - y >= 24:
                    blocks.append((y, x, 'graphic', ''))
            events.extend((kind, text) for _, _, kind, text in sorted(blocks))
    return events


def outline(raw, suffix):
    if suffix == '.pdf':
        return pdf_outline(raw)
    text = raw.decode('utf-8')
    if suffix == '.md':
        from markdown_it import MarkdownIt
        markdown = MarkdownIt('commonmark').enable('table')
        tokens = markdown.parse(text)
        for index in range(len(tokens) - 5):
            label, links = tokens[index + 1], tokens[index + 4]
            if (tokens[index].type == 'paragraph_open' and tokens[index].level == 0
                    and tokens[index + 3].type == 'paragraph_open'
                    and label.content == '**In this report**'
                    and any(part.type == 'link_open' and (part.attrGet('href') or '').startswith('#')
                            for part in links.children or [])):
                del tokens[index:index + 6]
                break
        text = markdown.renderer.render(tokens, markdown.options, {})
    parser = Outline()
    parser.feed(text)
    parser.close()
    parser.flush()
    return parser.events


def labels(values):
    return isinstance(values, list) and all(isinstance(v, str) and v and v == clean(v) for v in values)


DIMENSIONS = {'directness', 'scope', 'timing', 'coverage'}


def validate_candidates(finding):
    """Compare reviewed alternatives for this claim, independent of its heading rank."""
    candidates = finding.get('candidates')
    if not isinstance(candidates, list) or not candidates:
        raise ValueError('score the candidate graphs for each finding')
    sources = set()
    selected = []
    scores = []
    for item in candidates:
        if not isinstance(item, dict) or not labels([item.get('source'), item.get('why')]):
            raise ValueError('each candidate needs an evidence identity and rationale')
        if item['source'] in sources:
            raise ValueError('duplicate graph candidate')
        sources.add(item['source'])
        marks = item.get('scores')
        if (not isinstance(marks, dict) or set(marks) != DIMENSIONS
                or any(type(value) is not int or not 0 <= value <= 2 for value in marks.values())):
            raise ValueError('score directness, scope, timing and coverage from 0 to 2')
        captions = item.get('figures')
        if not labels(captions):
            raise ValueError('list selected captions or an empty list for supporting evidence')
        scores.append(sum(marks.values()))
        selected.extend((caption, scores[-1]) for caption in captions)
    if [caption for caption, _ in selected] != finding['figures']:
        raise ValueError('graph selections must cover the finding captions in reading order')
    ranks = [score for _, score in selected]
    if ranks[0] != max(scores) or ranks != sorted(ranks, reverse=True):
        raise ValueError('a stronger graph must lead this finding')


def validate_findings(plan, references):
    """Reconcile the source inventory with decisions before comparing any charts."""
    inputs, claims = plan.get('inputs'), plan.get('claims')
    if not isinstance(inputs, dict) or not inputs or not isinstance(claims, dict) or not claims:
        raise ValueError('inventory sources and rank material claims before choosing graphs')
    if not labels(list(inputs) + list(claims)):
        raise ValueError('stable source and claim identities required')
    for ref in references:
        if '/grafana-assistant-app/workspace/' in (ref.get('url') or ''):
            if (not isinstance(inputs.get(ref['id']), dict)
                    or inputs[ref['id']].get('kind') != 'workspace'):
                raise ValueError('missing workspace review: ' + ref['id'])
    for name, item in inputs.items():
        if not isinstance(item, dict) or not labels([item.get('kind')]):
            raise ValueError('source type required')
        required = {'workspace': ('conversation', 'report', 'panels'),
                    'thread': ('parent', 'replies', 'corrections')}.get(item['kind'], ('scope',))
        if not labels([item.get(key) for key in required]):
            raise ValueError(f'{name}: account for {", ".join(required)} separately')
    relationships = set()
    for name, item in inputs.items():
        if item['kind'] != 'rhyming-incident':
            continue
        links = item.get('linked')
        if not labels(links) or not labels([item.get('coverage')]):
            raise ValueError(f'{name}: record linked investigations and coverage')
        for link in links:
            if inputs.get(link, {}).get('kind') != 'workspace':
                raise ValueError(f'{name}: missing linked investigation {link}')
            relationships.add((name, link))
    covered, ranked = set(), {}
    for key, claim in claims.items():
        if not isinstance(claim, dict) or not labels([claim.get(k) for k in
                ('claim', 'evidence', 'why', 'decision')]):
            raise ValueError(f'{key}: document the claim, verification, decision and reason')
        sources = claim.get('sources')
        if not labels(sources) or not sources or not set(sources) <= inputs.keys():
            raise ValueError(f'{key}: cite inventoried sources')
        covered.update(sources)
        relationships = {(i, w) for i, w in relationships if i not in sources or w not in sources}
        if claim.get('status') not in ('confirmed', 'contradicted', 'inconclusive', 'unverified'):
            raise ValueError(f'{key}: classify the checked claim')
        scores = claim.get('scores')
        if (not isinstance(scores, dict) or set(scores) != {'impact', 'discrimination', 'action'}
                or any(type(v) is not int or not 0 <= v <= 2 for v in scores.values())):
            raise ValueError(f'{key}: score impact, discrimination and action from 0 to 2')
        heading = claim['decision']
        if (claim.get('confidence') == 'high'
                and not labels([claim.get('attribution')])):
            raise ValueError(f'{key}: record the attributed assessment for the opening')
        if heading not in ('support', 'omit'):
            ranked[heading] = max(ranked.get(heading, 0), sum(scores.values()))
    if relationships:
        raise ValueError('each incident and linked investigation need a joint assessment')
    if covered != inputs.keys():
        raise ValueError('source without an explicit claim disposition')
    headings = [f.get('heading') for f in plan['findings'] if isinstance(f, dict)]
    if not labels(headings) or set(headings) != ranked.keys():
        raise ValueError('match each ranked claim to an exact headline and vice versa')
    if headings != sorted(headings, key=ranked.get, reverse=True):
        raise ValueError('a stronger finding must lead before graph selection')


def validate_plan(plan, references=()):
    if not isinstance(plan, dict) or not isinstance(plan.get('rationale'), str) or not plan['rationale'].strip():
        raise ValueError('opening review and rationale required')
    if 'next_steps' in plan:
        actions = plan['next_steps']
        if not labels(actions) or len(set(actions)) != len(actions):
            raise ValueError('Next Steps requires distinct reviewed action labels')
        priorities = [re.match(r'P([0-9]+)\b', label) for label in actions]
        if any(priority is None for priority in priorities):
            raise ValueError('Next Steps actions need a priority prefix')
        ranks = [int(priority[1]) for priority in priorities]
        if ranks != sorted(ranks):
            raise ValueError('Next Steps priorities must be in ranked order')
    if plan.get('mode') in ('source-only', 'exposure', 'telemetry-unavailable'):
        if plan.get('findings') or plan.get('retained'):
            raise ValueError('headline figures require telemetry review')
        return
    if not labels([plan.get('review_id')]):
        raise ValueError('a fresh graph review identity is required')
    findings = plan.get('findings')
    if plan.get('mode') != 'telemetry' or not isinstance(findings, list) or not findings:
        raise ValueError('ranked findings required')
    validate_findings(plan, references)
    seen = []
    for rank, finding in enumerate(findings, 1):
        if not isinstance(finding, dict) or not labels([finding.get('heading')]):
            raise ValueError('finding heading required')
        if not finding['heading'].startswith(f'{rank}. '):
            raise ValueError('finding rank mismatch')
        figures = finding.get('figures')
        if not labels(figures) or not figures:
            raise ValueError('each finding needs a figure')
        validate_candidates(finding)
        seen.extend(figures)
    if not labels(plan.get('retained')):
        raise ValueError('declare retained captions, including an empty list')
    for number, label in enumerate(seen, 1):
        if not label.startswith(f'Figure {number}. '):
            raise ValueError('figure numbering must follow reading order')
    # Supporting figures may occur between the displaced charts.
    last = len(seen)
    for label in plan['retained']:
        match = re.match(r'Figure ([1-9][0-9]*)\. ', label)
        if not match or int(match[1]) <= last:
            raise ValueError('retained figures must follow headline figures in reading order')
        last = int(match[1])


def check_next_steps(events, first_after_findings, actions):
    if actions is None:
        return
    headings = {'h1', 'h2', 'h3', 'pdf'}
    starts = [position for position, (kind, text) in enumerate(events)
              if kind in headings and text == 'Next Steps']
    if len(starts) != 1 or starts[0] < first_after_findings:
        raise ValueError('expected one Next Steps heading after the headline findings')
    if any(kind in headings and text == 'Proposed remediation' for kind, text in events):
        raise ValueError('ranked remediation belongs in Next Steps')
    section = []
    for kind, text in events[starts[0] + 1:]:
        if kind in headings - {'pdf'} or text in ('What the evidence shows', 'Evidence index'):
            break
        section.append((kind, text))
    if actions and events[starts[0]][0] != 'pdf':
        if not section or section[0][0] != 'table':
            raise ValueError('Next Steps must begin with the ranked remediation table')
        end = next((i for i, (kind, _) in enumerate(section) if kind == 'table_end'), len(section))
        section = section[1:end]
    body = ' '.join(text for _, text in section)
    position = 0
    for action in actions:
        match = body.find(action, position)
        if match < 0:
            raise ValueError(f'Next Steps is missing a ranked action in order: {action}')
        position = match + len(action)


def check(events, plan):
    """Require the opening in reading order, before any menu, action or detail."""
    if plan['mode'] != 'telemetry':
        check_next_steps(events, 0, plan.get('next_steps'))
        return
    pos = 0

    def current():
        return events[pos] if pos < len(events) else ('end', '')

    def expect(kinds, label, *, prefix=False):
        nonlocal pos
        kind, text = current()
        matches = text == label or (prefix and text.startswith(label) and
                                    text[len(label)] in ' .,;:–—([')
        if kind not in kinds or not matches:
            raise ValueError(f'expected {label or "graphic"} at block {pos + 1}')
        pos += 1

    def figure(caption):
        # HTML permits a figcaption on either side of its graphic.
        leading = current()[0] == 'figcaption'
        if leading:
            expect({'figcaption'}, caption, prefix=True)
        expect({'graphic'}, '')
        if not leading:
            expect({'figcaption', 'p', 'pdf'}, caption, prefix=True)

    def interruption(text):
        return text.casefold().startswith(('in this report', 'table of contents', 'contents',
                                           'proposed remediation', 'next steps', 'supporting detail', 'figure '))

    # Allow only title, metadata and current status ahead of the opening.
    while pos < 3 and current()[0] in ('p', 'text', 'pdf', 'h1') and current()[1].casefold() != 'key findings':
        if interruption(current()[1]):
            raise ValueError('navigation or detail precedes key findings')
        pos += 1
    expect({'h2', 'pdf'}, 'Key Findings' if current()[1] == 'Key Findings' else 'Key findings')
    expect({'p', 'pdf'}, 'Bottom line.', prefix=True)
    summary = events[pos - 1][1]
    for key, claim in plan['claims'].items():
        if (claim.get('confidence') == 'high'
                and claim['attribution'] not in summary):
            raise ValueError(f'{key}: source assessment missing from bottom line')
    for i, finding in enumerate(plan['findings']):
        if i == 1 and current()[1] in ('Timeline', 'Incident timeline'):
            pos += 1
            while current()[0] in ('table', 'table_end', 'text', 'p', 'pdf') and current()[1] != finding['heading']:
                if interruption(current()[1]):
                    raise ValueError('opening interrupted after timeline')
                pos += 1
        expect({'h3', 'pdf'}, finding['heading'])
        kind, text = current()
        if kind in ('p', 'pdf') and not interruption(text):
            pos += 1  # optional comparison line
        for caption in finding['figures']:
            figure(caption)

    check_next_steps(events, pos, plan.get('next_steps'))

    for caption in plan['retained']:
        while pos < len(events) and not current()[1].startswith(caption):
            pos += 1
        if pos == len(events):
            raise ValueError(f'missing historical caption {caption}')
        if events[pos - 1][0] == 'graphic':
            pos -= 1
        figure(caption)
