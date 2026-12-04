#!/usr/bin/env python3
"""Compatibility entry point; the AWS MCP skill owns the bounded explorer."""
import importlib.util
from pathlib import Path

_path = Path(__file__).resolve().parents[1] / 'skills/aws-mcp/scripts/aws_mcp_explore.py'
_spec = importlib.util.spec_from_file_location('aws_mcp_explore_runtime', _path)
_runtime = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_runtime)
globals().update({key: value for key, value in vars(_runtime).items() if not key.startswith('_')})
if __name__ == '__main__':
    _runtime.main()
