from __future__ import annotations
import argparse
from pathlib import Path
import sys

REQUIRED_FILES = [
    'GOVERNANCE/ENGINEERING_CONSTITUTION.md',
    'GOVERNANCE/RELEASE_GATES.md',
    'GOVERNANCE/AGENT_EXECUTION_RULES.md',
    'ARCHITECTURE/SYSTEM_CONTEXT.md',
    'TASKS/CURRENT_ITERATION.md',
    'RELEASES/RELEASE_V0_1.md',
    'app/main.py',
    'app/static/index.html',
    'tests/integration/test_ui_ws.py',
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--strict', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    missing = [f for f in REQUIRED_FILES if not (root / f).exists()]
    if missing:
        print({'passed': False, 'missing_files': missing})
        return 1 if args.strict else 0
    print({'passed': True, 'missing_files': []})
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
