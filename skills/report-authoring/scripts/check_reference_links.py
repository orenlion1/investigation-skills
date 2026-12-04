#!/usr/bin/env python3
"""Compatibility entry point for the publication-owned reference validator."""
import importlib.util
from pathlib import Path

_path = Path(__file__).resolve().parents[2] / 'publish-it/scripts/check_reference_links.py'
_spec = importlib.util.spec_from_file_location('publication_reference_runtime', _path)
_runtime = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_runtime)
globals().update({key: value for key, value in vars(_runtime).items() if not key.startswith('_')})
if __name__ == '__main__':
    raise SystemExit(_runtime.main())
