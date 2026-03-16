from __future__ import annotations

from src.agents.base_rag_agent import BaseRAGAgent


class TechAgent(BaseRAGAgent):
    """Agente RAG especializado en Soporte Tecnico."""

    def __init__(self):
        super().__init__(
            domain="tech",
            system_instruction=(
                "Responde sobre soporte TI, seguridad informatica, autenticacion,"
                " conectividad VPN y buenas practicas operativas."
            ),
        )
