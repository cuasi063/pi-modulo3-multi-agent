from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from src.config import settings
from src.schemas import RouteDecision


class OrchestratorAgent:
    """Clasifica la intencion y enruta a HR, Tech o Finance."""

    def __init__(self):
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=0,
            api_key=settings.openai_api_key,
        )
        self.structured_llm = self.llm.with_structured_output(RouteDecision)

    @staticmethod
    def _fallback_by_keywords(query: str) -> RouteDecision:
        q = query.lower()

        hr_kw = ["vacaciones", "licencia", "ausencia", "rrhh", "nomina", "teletrabajo", "beneficio"]
        tech_kw = ["password", "contrasena", "vpn", "phishing", "correo", "soporte", "ti", "seguridad"]
        finance_kw = ["factura", "presupuesto", "flujo de caja", "liquidez", "contable", "finanzas", "impuesto"]

        hr_score = sum(1 for k in hr_kw if k in q)
        tech_score = sum(1 for k in tech_kw if k in q)
        fin_score = sum(1 for k in finance_kw if k in q)

        scores = {"hr": hr_score, "tech": tech_score, "finance": fin_score}
        domain = max(scores, key=scores.get)
        confidence = 0.65 if scores[domain] > 0 else 0.34

        return RouteDecision(
            domain=domain,
            confidence=confidence,
            reason="Fallback por palabras clave ante fallo de clasificacion estructurada.",
        )

    def route(self, query: str, callbacks: list[Any] | None = None) -> RouteDecision:
        router_prompt = """
Eres el Agente Orquestador de una empresa SaaS.
Tu tarea es clasificar una consulta en uno de estos dominios:
- hr: Recursos Humanos (vacaciones, licencias, ausencias, nomina, politicas de personal)
- tech: Soporte Tecnico TI (accesos, contrasenas, seguridad, vpn, incidentes)
- finance: Finanzas (presupuestos, facturas, contabilidad, flujo de caja)

Responde SOLO con la estructura solicitada.
""".strip()

        config = {"callbacks": callbacks} if callbacks else None

        try:
            decision: RouteDecision = self.structured_llm.invoke(
                [SystemMessage(content=router_prompt), HumanMessage(content=query)],
                config=config,
            )
            return decision
        except Exception:
            return self._fallback_by_keywords(query)
