from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class RouteDecision(BaseModel):
    """Salida estructurada del orquestador para routing."""

    domain: Literal["hr", "tech", "finance"] = Field(
        description="Dominio correcto para responder la consulta"
    )
    confidence: float = Field(ge=0.0, le=1.0, description="Confianza de la clasificacion")
    reason: str = Field(description="Motivo breve de la clasificacion")


class RetrievedDoc(BaseModel):
    """Documento recuperado en RAG."""

    source: str = Field(description="Archivo o fuente del documento")
    score: float = Field(description="Relevancia del documento")
    snippet: str = Field(description="Fragmento breve del documento")


class AgentResult(BaseModel):
    """Resultado del agente especializado."""

    domain: Literal["hr", "tech", "finance"]
    answer: str
    retrieved_docs: list[RetrievedDoc]


class EvalScore(BaseModel):
    """Puntaje de calidad de la respuesta final (BONUS)."""

    score_1_to_10: int = Field(ge=1, le=10)
    reason: str


class ExecutionRun(BaseModel):
    """Registro de una ejecucion completa del sistema."""

    run_id: str
    timestamp: datetime
    query: str
    expected_intent: Literal["hr", "tech", "finance"] | None = None
    predicted_intent: Literal["hr", "tech", "finance"]
    routing_confidence: float
    final_answer: str
    retrieved_docs: list[RetrievedDoc]
    langfuse_trace_id: str | None = None
    score_1_to_10: int | None = None
