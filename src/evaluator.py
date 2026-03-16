from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from src.config import settings
from src.schemas import EvalScore


class ResponseEvaluator:
    """Evaluator BONUS: asigna score 1-10 y lo registra en Langfuse."""

    def __init__(self):
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=0,
            api_key=settings.openai_api_key,
        )
        self.structured_llm = self.llm.with_structured_output(EvalScore)

    def evaluate(self, query: str, answer: str, callbacks: list[Any] | None = None) -> EvalScore:
        system_prompt = """
Eres un evaluador de calidad de respuestas RAG en espanol.
Asigna un score entero de 1 a 10 considerando:
- relevancia de la respuesta para la consulta,
- completitud,
- claridad,
- fundamentacion aparente.
""".strip()

        config = {"callbacks": callbacks} if callbacks else None

        try:
            return self.structured_llm.invoke(
                [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=f"Consulta: {query}\n\nRespuesta: {answer}"),
                ],
                config=config,
            )
        except Exception:
            return EvalScore(score_1_to_10=5, reason="Fallback por error del evaluator")


def registrar_score_langfuse(
    langfuse_client: Any,
    trace_ref: Any,
    score: int,
    reason: str,
    run_id: str,
) -> None:
    """Registra score en Langfuse con adaptacion a distintas versiones del SDK."""
    payload = {
        "name": "quality_score",
        "value": score,
        "comment": f"{reason} | run_id={run_id}",
    }

    if trace_ref is not None:
        trace_id = getattr(trace_ref, "id", None)
        if trace_id:
            payload["trace_id"] = trace_id

        score_fn = getattr(trace_ref, "score", None)
        if callable(score_fn):
            try:
                score_fn(name=payload["name"], value=payload["value"], comment=payload["comment"])
                return
            except Exception:
                pass

    if langfuse_client is None:
        return

    for method_name in ("create_score", "score"):
        fn = getattr(langfuse_client, method_name, None)
        if not callable(fn):
            continue
        try:
            fn(**payload)
            return
        except Exception:
            continue
