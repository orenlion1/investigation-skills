#!/usr/bin/env python3
"""Convert a UTF-8 identifier list into a private disclosure fingerprint JSON file."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 48 * 1024
SCANNER = runpy.run_path(str(ROOT / 'scripts' / 'scan-institutional-data.py'))
valid_fingerprint = SCANNER['valid_fingerprint']


def generate_fingerprints(identifiers, *, token_lines=()):
    normalize = SCANNER['normalize']
    pending = set(token_lines)
    entries = {}
    for line_number, identifier in enumerate(identifiers, 1):
        if not identifier.strip():
            continue
        canonical = normalize(identifier)
        if not 3 <= len(canonical) <= 128:
            raise ValueError(f'Line {line_number} must normalize to 3–128 ASCII letters or digits.')
        digest = hashlib.sha256(canonical.encode()).hexdigest()
        entry = {'length': len(canonical), 'sha256': digest}
        if line_number in pending:
            if not re.fullmatch('[A-Za-z0-9]+', identifier.strip()):
                raise ValueError(f'Line {line_number} must contain one ASCII token.')
            entry['match'] = 'token'
            pending.remove(line_number)
        if entries.setdefault(digest, entry) != entry:
            raise ValueError(f'Line {line_number} duplicates an identifier with a different match mode.')
    if pending:
        raise ValueError('Each --token-line must point to a nonblank line in the source.')
    if not entries:
        raise ValueError('The identifier list is empty.')
    return list(entries.values())


def write_fingerprints(destination, entries):
    if destination.resolve().is_relative_to(ROOT):
        raise ValueError('Choose an output file outside the repository.')
    payload = (json.dumps(entries, separators=(',', ':')) + '\n').encode()
    if len(payload) > MAX_BYTES:
        raise ValueError('The fingerprint JSON exceeds GitHub Actions’ 48 KiB secret limit.')
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            os.fchmod(handle.fileno(), 0o600)
            handle.write(payload)
            handle.flush()
            os.link(temporary, destination)
        finally:
            temporary.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='Text file with one identifier per line')
    parser.add_argument('output', type=Path, help='New JSON file outside this checkout')
    parser.add_argument('--token-line', action='append', type=int, default=[],
                        help='Match this line as a standalone token only; repeat to select more lines')
    args = parser.parse_args()
    try:
        with args.input.expanduser().open(encoding='utf-8-sig') as source:
            entries = generate_fingerprints(source, token_lines=args.token_line)
        write_fingerprints(args.output.expanduser(), entries)
    except FileExistsError:
        print('The output path already exists. Choose a new filename.', file=sys.stderr)
        return 1
    except UnicodeError:
        print('The identifier list must be UTF-8 text.', file=sys.stderr)
        return 1
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    except OSError:
        print('Could not read the input or write the private output file.', file=sys.stderr)
        return 1
    print(f'Wrote {len(entries)} unique fingerprints.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
