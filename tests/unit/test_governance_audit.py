import subprocess
import sys
from pathlib import Path


def test_governance_audit_passes():
    root = Path(__file__).resolve().parents[2]
    result = subprocess.run([sys.executable, 'scripts/governance_audit.py', '--strict'], cwd=root, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
