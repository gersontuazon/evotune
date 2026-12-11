"""Enable source-tree imports when using the virtualenv's pytest executable."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
