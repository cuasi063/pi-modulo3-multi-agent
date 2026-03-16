from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.data_pipeline import build_all_vectorstores  # noqa: E402


def main() -> None:
    stats = build_all_vectorstores()
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    print("\nVector stores construidos correctamente.")


if __name__ == "__main__":
    main()
