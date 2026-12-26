"""Run Stage 5 statistical analysis and write stage5_statistics.json."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from stage5.analysis import main

if __name__ == "__main__":
    main()
