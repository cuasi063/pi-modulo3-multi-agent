from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.multi_agent_system import MultiAgentSystem  # noqa: E402


def main() -> None:
    test_queries_path = ROOT / "test_queries.json"
    output_path = ROOT / "outputs" / "execution_runs.json"

    system = MultiAgentSystem()
    summary = system.run_batch_from_file(test_queries_path, output_path)

    print("Resumen de ejecucion:")
    print(json.dumps(
        {
            "total_runs": summary["total_runs"],
            "routing_hits": summary["routing_hits"],
            "routing_accuracy": summary["routing_accuracy"],
            "output": str(output_path),
        },
        indent=2,
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
