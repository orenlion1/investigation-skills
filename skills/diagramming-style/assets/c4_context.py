#!/usr/bin/env python3
"""Fictional teaching example: a C4 system context view with the Python `diagrams` package.

Usage: python3 c4_context.py OUTPUT_DIRECTORY
Writes c4-context-light and c4-context-dark as SVG and DOT from one definition.
Requires `diagrams` and Graphviz. Scope and notation captions belong beside the render.
"""
from pathlib import Path
import sys

from diagrams import Diagram
from diagrams.c4 import Person, Relationship, System

# Canvas, text, and relationship colours per theme; element fills keep the package defaults.
THEMES = {
    'light': {'canvas': '#ffffff', 'text': '#0f172a', 'line': '#475569'},
    'dark': {'canvas': '#0f172a', 'text': '#f1f5f9', 'line': '#94a3b8'},
}


def draw(directory, theme):
    palette = THEMES[theme]

    def relationship(label):
        # The package draws relationships dashed; solid keeps a broken line for secondary flows.
        return Relationship(label, style='solid', color=palette['line'], fontcolor=palette['text'])

    with Diagram('System context diagram for the Order Service',
                 filename=str(Path(directory) / f'c4-context-{theme}'),
                 outformat=['svg', 'dot'], show=False, direction='TB',
                 graph_attr={'bgcolor': palette['canvas'], 'fontcolor': palette['text'],
                             'splines': 'spline', 'ranksep': '1.3'}):
        customer = Person(name='Customer', description='Places and tracks orders.')
        orders = System(name='Order Service',
                        description='Accepts orders and reports their status.')
        payments = System(name='Payment Provider',
                          description='Authorizes and captures payments.', external=True)
        email = System(name='E-mail System', description='Delivers order notifications.',
                       external=True)
        customer >> relationship('Places orders using [HTTPS]') >> orders
        orders >> relationship('Requests payment authorization from [JSON/HTTPS]') >> payments
        orders >> relationship('Sends notifications using [SMTP]') >> email
        email >> relationship('Delivers notifications to') >> customer


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    for name in THEMES:
        draw(sys.argv[1], name)
