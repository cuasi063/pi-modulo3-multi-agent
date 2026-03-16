from __future__ import annotations

import json
import shutil
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

from src.config import DATA_DIR, OUTPUT_DIR, VECTORSTORE_DIR, settings

ALLOWED_SUFFIXES = {".txt", ".md", ".csv"}
DOMAINS = ("hr", "tech", "finance")


def _load_documents(domain: str) -> list[Document]:
    domain_dir = DATA_DIR / f"{domain}_docs"
    docs: list[Document] = []

    for path in sorted(domain_dir.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in ALLOWED_SUFFIXES:
            continue

        content = path.read_text(encoding="utf-8", errors="ignore").strip()
        if not content:
            continue

        docs.append(
            Document(
                page_content=content,
                metadata={
                    "source": str(path.relative_to(DATA_DIR)).replace("\\", "/"),
                    "domain": domain,
                },
            )
        )

    return docs


def _split_documents(documents: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    return splitter.split_documents(documents)


def build_domain_vectorstore(domain: str) -> dict:
    if domain not in DOMAINS:
        raise ValueError(f"Dominio invalido: {domain}")

    docs = _load_documents(domain)
    if not docs:
        raise ValueError(
            f"No se encontraron documentos para {domain}. Revisa {DATA_DIR / f'{domain}_docs'}"
        )

    chunks = _split_documents(docs)
    if len(chunks) < settings.min_chunks_per_domain:
        raise ValueError(
            f"Dominio {domain} tiene {len(chunks)} chunks. Minimo requerido: {settings.min_chunks_per_domain}."
        )

    persist_dir = VECTORSTORE_DIR / domain
    if persist_dir.exists():
        shutil.rmtree(persist_dir)
    persist_dir.mkdir(parents=True, exist_ok=True)

    embeddings = OpenAIEmbeddings(
        model=settings.embedding_model,
        api_key=settings.openai_api_key,
    )

    vectorstore = Chroma(
        collection_name=f"{domain}_docs",
        persist_directory=str(persist_dir),
        embedding_function=embeddings,
    )
    vectorstore.add_documents(chunks)

    return {
        "domain": domain,
        "num_docs": len(docs),
        "num_chunks": len(chunks),
        "vectorstore_dir": str(persist_dir),
    }


def build_all_vectorstores() -> dict:
    stats = {"domains": [], "total_chunks": 0}

    for domain in DOMAINS:
        domain_stats = build_domain_vectorstore(domain)
        stats["domains"].append(domain_stats)
        stats["total_chunks"] += domain_stats["num_chunks"]

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "chunk_stats.json").write_text(
        json.dumps(stats, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    return stats

