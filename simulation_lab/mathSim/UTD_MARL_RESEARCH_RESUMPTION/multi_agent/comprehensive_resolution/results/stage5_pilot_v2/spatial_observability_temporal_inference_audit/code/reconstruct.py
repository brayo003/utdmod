"""Step 1: reconstruct per-decision-step audit arrays and save under audit raw/."""
from __future__ import annotations

import json

from common import reconstruct_dataset


def main() -> None:
    out = reconstruct_dataset(save=True)
    print(json.dumps(out["validations"], indent=2))


if __name__ == "__main__":
    main()
