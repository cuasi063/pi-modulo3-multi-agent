from __future__ import annotations

from src.agents.base_rag_agent import BaseRAGAgent


class HRAgent(BaseRAGAgent):
    """Agente RAG especializado en Recursos Humanos."""

    def __init__(self):
        super().__init__(
            domain="hr",
            system_instruction=(
                "Responde sobre politicas de RR. HH., vacaciones, ausencias, teletrabajo,"
                " desarrollo de talento y bienestar laboral."
            ),
        )
