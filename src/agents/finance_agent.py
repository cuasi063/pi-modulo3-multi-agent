from __future__ import annotations

from src.agents.base_rag_agent import BaseRAGAgent


class FinanceAgent(BaseRAGAgent):
    """Agente RAG especializado en Finanzas."""

    def __init__(self):
        super().__init__(
            domain="finance",
            system_instruction=(
                "Responde sobre presupuestos, flujo de caja, facturacion,"
                " contabilidad basica y conceptos financieros para negocio."
            ),
        )
