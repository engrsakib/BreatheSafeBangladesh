from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass

import httpx
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, DocumentChunk


class RAGUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class RAGConfig:
    base_url: str
    chat_model: str
    embedding_model: str
    embedding_dimensions: int
    chunk_size: int
    chunk_overlap: int

    @classmethod
    def from_env(cls) -> "RAGConfig":
        return cls(
            base_url=os.getenv("OLLAMA_BASE_URL", "http://ollama:11434").rstrip("/"),
            chat_model=os.getenv("OLLAMA_CHAT_MODEL", "llama3.2:3b"),
            embedding_model=os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text"),
            embedding_dimensions=int(os.getenv("OLLAMA_EMBEDDING_DIMENSIONS", "768")),
            chunk_size=max(200, int(os.getenv("RAG_CHUNK_SIZE", "1200"))),
            chunk_overlap=max(0, int(os.getenv("RAG_CHUNK_OVERLAP", "150"))),
        )


class OllamaClient:
    def __init__(self, config: RAGConfig | None = None):
        self.config = config or RAGConfig.from_env()

    async def _post(self, path: str, payload: dict) -> dict:
        try:
            async with httpx.AsyncClient(base_url=self.config.base_url, timeout=60) as client:
                response = await client.post(path, json=payload)
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise RAGUnavailable(f"Ollama is unavailable at {self.config.base_url}: {exc}") from exc

    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(base_url=self.config.base_url, timeout=5) as client:
                return (await client.get("/api/tags")).is_success
        except httpx.HTTPError:
            return False

    async def embed(self, text: str) -> list[float]:
        data = await self._post("/api/embeddings", {"model": self.config.embedding_model, "prompt": text})
        embedding = data.get("embedding")
        if not isinstance(embedding, list) or len(embedding) != self.config.embedding_dimensions:
            raise RAGUnavailable(f"Ollama embedding dimension mismatch: expected {self.config.embedding_dimensions}")
        return [float(value) for value in embedding]

    async def answer(self, question: str, context: str) -> str:
        prompt = ("Answer only from the supplied context. If the context does not support an answer, say so clearly. "
                  "Do not invent current AQI, forecasts, predictions, measurements, or citations.\n\n"
                  f"Context:\n{context}\n\nQuestion: {question}")
        data = await self._post("/api/chat", {"model": self.config.chat_model, "stream": False, "messages": [{"role": "user", "content": prompt}]})
        message = data.get("message", {}).get("content")
        if not isinstance(message, str) or not message.strip():
            raise RAGUnavailable("Ollama returned an empty answer")
        return message.strip()


def split_text(text: str, size: int, overlap: int) -> list[str]:
    clean = " ".join(text.split())
    if not clean:
        return []
    step = max(1, size - min(overlap, size - 1))
    return [clean[start:start + size] for start in range(0, len(clean), step)]


async def index_documents(session: AsyncSession, documents: list[dict[str, str]], client: OllamaClient) -> int:
    count = 0
    for item in documents:
        title, source, content = item["title"].strip(), item["source"].strip(), item["content"].strip()
        if not title or not source or not content:
            raise ValueError("Each document requires non-empty title, source, and content")
        document = (await session.execute(select(Document).where(Document.source == source))).scalar_one_or_none()
        if document is None:
            document = Document(title=title, source=source, content_hash=hashlib.sha256(content.encode()).hexdigest())
            session.add(document)
            await session.flush()
        else:
            document.title = title
            document.content_hash = hashlib.sha256(content.encode()).hexdigest()
            await session.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))
        for index, chunk in enumerate(split_text(content, client.config.chunk_size, client.config.chunk_overlap)):
            session.add(DocumentChunk(document_id=document.id, chunk_index=index, content=chunk, embedding=await client.embed(chunk)))
            count += 1
    await session.commit()
    return count


async def answer_question(session: AsyncSession, question: str, client: OllamaClient, limit: int = 5) -> tuple[str, list[DocumentChunk], str]:
    query_embedding = await client.embed(question)
    chunks = (await session.execute(select(DocumentChunk).order_by(DocumentChunk.embedding.cosine_distance(query_embedding)).limit(limit))).scalars().all()
    if not chunks:
        raise RAGUnavailable("No indexed documents are available")
    context = "\n\n".join(f"[Source {index + 1}] {chunk.content}" for index, chunk in enumerate(chunks))
    return await client.answer(question, context), list(chunks), client.config.chat_model
