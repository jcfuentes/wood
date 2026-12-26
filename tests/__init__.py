"""Lets the tests import the code in src/, as the scripts there do."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
