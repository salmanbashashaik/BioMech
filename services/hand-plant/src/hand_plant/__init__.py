"""hand-plant reuses signal-twin's GraspClass enum directly rather than
duplicating it -- this runs first (package __init__, before any submodule
import) so it doesn't depend on import statement order within a module."""

import sys
from pathlib import Path

_SIGNAL_TWIN_SRC = str(Path(__file__).resolve().parents[3] / "signal-twin" / "src")
if _SIGNAL_TWIN_SRC not in sys.path:
    sys.path.insert(0, _SIGNAL_TWIN_SRC)
