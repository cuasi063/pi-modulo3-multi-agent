from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

required_files = [
    ROOT / "README.md",
    ROOT / "requirements.txt",
    ROOT / ".env.example",
    ROOT / "test_queries.json",
    ROOT / "multi_agent_system.ipynb",
    ROOT / "src" / "multi_agent_system.py",
    ROOT / "src" / "agents" / "orchestrator.py",
    ROOT / "src" / "agents" / "hr_agent.py",
    ROOT / "src" / "agents" / "tech_agent.py",
    ROOT / "src" / "agents" / "finance_agent.py",
]

for file_path in required_files:
    print(f"[{'OK' if file_path.exists() else 'FALTA'}] {file_path.relative_to(ROOT)}")

for domain in ("hr", "tech", "finance"):
    d = ROOT / "data" / f"{domain}_docs"
    files = list(d.glob("*.md")) if d.exists() else []
    print(f"[INFO] data/{domain}_docs -> {len(files)} archivos .md")

queries = json.loads((ROOT / "test_queries.json").read_text(encoding="utf-8"))
print(f"[INFO] test_queries -> {len(queries)} consultas")

runs_path = ROOT / "outputs" / "execution_runs.json"
print(f"[INFO] outputs/execution_runs.json existe: {runs_path.exists()}")
