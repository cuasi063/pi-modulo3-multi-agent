from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from dotenv import load_dotenv

from src.agents.finance_agent import FinanceAgent
from src.agents.hr_agent import HRAgent
from src.agents.orchestrator import OrchestratorAgent
from src.agents.tech_agent import TechAgent
from src.config import OUTPUT_DIR, settings
from src.evaluator import ResponseEvaluator, registrar_score_langfuse
from src.schemas import ExecutionRun

load_dotenv()


class MultiAgentSystem:
    """Sistema principal: orquestador + 3 agentes RAG + evaluator + Langfuse."""

    def __init__(self):
        self.orchestrator = OrchestratorAgent()
        self.agents = {
            "hr": HRAgent(),
            "tech": TechAgent(),
            "finance": FinanceAgent(),
        }
        self.evaluator = ResponseEvaluator()

        self.langfuse_client = None
        self.langfuse_callback = None
        self._init_langfuse()

    def _init_langfuse(self) -> None:
        if not settings.langfuse_enabled:
            return

        try:
            from langfuse import Langfuse

            self.langfuse_client = Langfuse(
                public_key=settings.langfuse_public_key,
                secret_key=settings.langfuse_secret_key,
                host=settings.langfuse_host,
            )
        except Exception:
            self.langfuse_client = None

        try:
            from langfuse.langchain import CallbackHandler

            self.langfuse_callback = CallbackHandler()
        except Exception:
            self.langfuse_callback = None

    def _callbacks(self) -> list[Any]:
        return [self.langfuse_callback] if self.langfuse_callback else []

    def _start_trace(self, query: str, run_id: str) -> Any:
        if not self.langfuse_client:
            return None

        trace_fn = getattr(self.langfuse_client, "trace", None)
        if not callable(trace_fn):
            return None

        try:
            return trace_fn(
                name="pi_modulo3_multiagente",
                input={"query": query},
                metadata={"run_id": run_id, "model": settings.openai_model},
            )
        except Exception:
            return None

    @staticmethod
    def _trace_event(trace_ref: Any, name: str, payload: dict) -> None:
        if trace_ref is None:
            return
        event_fn = getattr(trace_ref, "event", None)
        if callable(event_fn):
            try:
                event_fn(name=name, output=payload)
            except Exception:
                pass

    @staticmethod
    def _trace_update(trace_ref: Any, payload: dict) -> None:
        if trace_ref is None:
            return
        update_fn = getattr(trace_ref, "update", None)
        if callable(update_fn):
            try:
                update_fn(output=payload)
            except Exception:
                pass

    def run_single(
        self,
        query: str,
        expected_intent: str | None = None,
        run_id: str | None = None,
    ) -> ExecutionRun:
        run_id = run_id or f"run_{uuid4().hex[:10]}"
        callbacks = self._callbacks()
        trace_ref = self._start_trace(query=query, run_id=run_id)

        decision = self.orchestrator.route(query, callbacks=callbacks)
        self._trace_event(
            trace_ref,
            "routing",
            {
                "predicted_intent": decision.domain,
                "confidence": decision.confidence,
                "reason": decision.reason,
            },
        )

        domain_agent = self.agents[decision.domain]
        result = domain_agent.answer(query=query, callbacks=callbacks)
        self._trace_event(
            trace_ref,
            "rag_result",
            {
                "domain": result.domain,
                "retrieved_docs": [d.model_dump() for d in result.retrieved_docs],
            },
        )

        eval_result = self.evaluator.evaluate(
            query=query,
            answer=result.answer,
            callbacks=callbacks,
        )
        registrar_score_langfuse(
            langfuse_client=self.langfuse_client,
            trace_ref=trace_ref,
            score=eval_result.score_1_to_10,
            reason=eval_result.reason,
            run_id=run_id,
        )

        run = ExecutionRun(
            run_id=run_id,
            timestamp=datetime.now(timezone.utc),
            query=query,
            expected_intent=expected_intent,
            predicted_intent=decision.domain,
            routing_confidence=decision.confidence,
            final_answer=result.answer,
            retrieved_docs=result.retrieved_docs,
            langfuse_trace_id=getattr(trace_ref, "id", None),
            score_1_to_10=eval_result.score_1_to_10,
        )

        self._trace_update(
            trace_ref,
            {
                "predicted_intent": run.predicted_intent,
                "score_1_to_10": run.score_1_to_10,
                "final_answer": run.final_answer,
            },
        )

        flush_fn = getattr(self.langfuse_client, "flush", None)
        if callable(flush_fn):
            try:
                flush_fn()
            except Exception:
                pass

        return run

    def run_batch_from_file(self, test_queries_path: Path, output_path: Path) -> dict:
        entries = json.loads(test_queries_path.read_text(encoding="utf-8"))

        runs: list[dict] = []
        aciertos = 0

        for idx, item in enumerate(entries, start=1):
            query = item["query"]
            expected_intent = item.get("expected_intent")
            run = self.run_single(
                query=query,
                expected_intent=expected_intent,
                run_id=f"run_{idx:03d}",
            )
            run_dict = run.model_dump(mode="json")
            runs.append(run_dict)

            if expected_intent and expected_intent == run.predicted_intent:
                aciertos += 1

        summary = {
            "total_runs": len(runs),
            "routing_hits": aciertos,
            "routing_accuracy": round(aciertos / max(1, len(runs)), 4),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "runs": runs,
        }

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

        return summary


def main() -> None:
    test_queries_path = Path("test_queries.json")
    output_path = OUTPUT_DIR / "execution_runs.json"

    system = MultiAgentSystem()
    summary = system.run_batch_from_file(test_queries_path, output_path)

    print("Ejecucion completada")
    print(f"Total corridas: {summary['total_runs']}")
    print(f"Accuracy routing: {summary['routing_accuracy']:.2%}")
    print(f"Archivo de salida: {output_path}")


if __name__ == "__main__":
    main()
