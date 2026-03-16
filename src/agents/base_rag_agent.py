from __future__ import annotations

from typing import Any, Literal

from langchain_chroma import Chroma
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from src.config import VECTORSTORE_DIR, settings
from src.schemas import AgentResult, RetrievedDoc


class BaseRAGAgent:
    """Agente RAG base para un dominio especifico."""

    def __init__(
        self,
        domain: Literal["hr", "tech", "finance"],
        system_instruction: str,
    ):
        self.domain = domain
        self.system_instruction = system_instruction

        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=0,
            api_key=settings.openai_api_key,
        )
        embeddings = OpenAIEmbeddings(
            model=settings.embedding_model,
            api_key=settings.openai_api_key,
        )

        self.vectorstore = Chroma(
            collection_name=f"{domain}_docs",
            persist_directory=str(VECTORSTORE_DIR / domain),
            embedding_function=embeddings,
        )

        self.prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    """
Eres un agente especialista en {domain_name}.
Habla siempre en espanol.
Responde UNICAMENTE con base en el contexto recuperado.
Si el contexto no alcanza, dilo explicitamente y pide mas detalle.
Incluye referencias al final con formato [fuente: ...].
Instrucciones de dominio:
{system_instruction}
Contexto:
{context}
""".strip(),
                ),
                ("human", "Consulta del usuario: {query}"),
            ]
        )
        self.chain = self.prompt | self.llm | StrOutputParser()

    def _retrieve(self, query: str) -> list[tuple[Any, float]]:
        return self.vectorstore.similarity_search_with_relevance_scores(
            query=query,
            k=settings.retriever_k,
        )

    def answer(self, query: str, callbacks: list[Any] | None = None) -> AgentResult:
        retrieved_pairs = self._retrieve(query)

        docs: list[RetrievedDoc] = []
        context_parts: list[str] = []

        for doc, score in retrieved_pairs:
            source = str(doc.metadata.get("source", "desconocido"))
            snippet = doc.page_content[:280].replace("\n", " ").strip()
            docs.append(
                RetrievedDoc(
                    source=source,
                    score=float(round(score, 4)),
                    snippet=snippet,
                )
            )
            context_parts.append(f"[fuente: {source}]\n{doc.page_content}")

        context = "\n\n".join(context_parts) if context_parts else "Sin contexto disponible"

        config = {"callbacks": callbacks} if callbacks else None
        answer = self.chain.invoke(
            {
                "domain_name": self.domain,
                "system_instruction": self.system_instruction,
                "context": context,
                "query": query,
            },
            config=config,
        )

        return AgentResult(domain=self.domain, answer=answer, retrieved_docs=docs)
