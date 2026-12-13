#!/usr/bin/env python3
"""Print a component-flow Graphviz source in the light or dark palette (stdlib only).

The source is written once in the light palette of references/component-flow-profile.md.
The dark rendition swaps each colour for its counterpart, so both share one layout; a colour
outside the palette fails instead of rendering unthemed.
"""
import argparse
from pathlib import Path
import re
import sys

# Light colour -> dark counterpart, by role.
PALETTE = {
    '#ffffff': '#0f172a',  # canvas and component fill
    '#1f2937': '#f1f5f9',  # label text on the canvas and on outlined nodes
    '#475569': '#94a3b8',  # edges and group outlines
    '#0e7490': '#67e8f9',  # edge labels
    '#f05a28': '#ff8833',  # component and entry-point outline
    '#5c5c70': '#64748b',  # data store fill
    '#fafafa': '#fafafa',  # text on a data store
    '#e5e7eb': '#1e293b',  # supporting or external component fill
    '#6b7280': '#94a3b8',  # supporting or external component outline
    '#fb9d5a': '#fb9d5a',  # write or ingest path fill
    '#fbc55a': '#fbc55a',  # read or query path fill
    '#111827': '#111827',  # text on a path fill
}
COLOUR = re.compile(r'#[0-9A-Fa-f]{6}\b')


def themed(source, theme):
    """Return the source in the requested theme, rejecting colours outside the palette."""
    if theme not in ('light', 'dark'):
        raise ValueError(f'unknown theme: {theme}')
    unknown = sorted({match.lower() for match in COLOUR.findall(source)} - set(PALETTE))
    if unknown:
        raise ValueError('colour outside the component-flow palette: ' + ', '.join(unknown))
    if theme == 'light':
        return source
    return COLOUR.sub(lambda match: PALETTE[match.group(0).lower()], source)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('source', type=Path, help='Graphviz source in the light palette')
    parser.add_argument('--theme', choices=('light', 'dark'), required=True)
    arguments = parser.parse_args(argv)
    try:
        sys.stdout.write(themed(arguments.source.read_text(encoding='utf-8'), arguments.theme))
    except (OSError, ValueError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
