from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import Document
from app.modules.auth.dependencies import require_admin, require_guest
from .service import OllamaClient, RAGUnavailable, answer_question, index_documents

router = APIRouter(prefix="/rag", tags=["rag"])

class DocumentInput(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    source: str = Field(min_length=1, max_length=500)
    content: str = Field(min_length=1)

class QueryInput(BaseModel):
    question: str = Field(min_length=3, max_length=2000)

@router.get("/health")
async def rag_health(db: AsyncSession = Depends(get_db)):
    client = OllamaClient()
    available = await client.health()
    count = (await db.execute(select(func.count(Document.id)))).scalar_one()
    return {"status": "ready" if available else "unavailable", "ollama_available": available, "indexed_documents": count, "chat_model": client.config.chat_model, "embedding_model": client.config.embedding_model}

@router.post("/query")
async def rag_query(payload: QueryInput, db: AsyncSession = Depends(get_db), _=Depends(require_guest)):
    client = OllamaClient()
    if not await client.health():
        return {"answer": "No reliable source found right now. The knowledge service is temporarily offline.", "model": None, "citations": [], "status": "unavailable"}
    try:
        answer, chunks, model = await answer_question(db, payload.question, client)
    except RAGUnavailable as exc:
        raise HTTPException(status_code=503, detail={"status": "unavailable", "reason": str(exc)}) from exc
    return {"answer": answer, "model": model, "citations": [{"document_id": chunk.document_id, "chunk_id": chunk.id, "content": chunk.content} for chunk in chunks]}

@router.post("/reindex")
async def rag_reindex(payload: list[DocumentInput], db: AsyncSession = Depends(get_db), _=Depends(require_admin)):
    client = OllamaClient()
    if not await client.health():
        raise HTTPException(status_code=503, detail={"status": "unavailable", "reason": "ollama_unavailable"})
    try:
        count = await index_documents(db, [item.model_dump() for item in payload], client)
    except RAGUnavailable as exc:
        raise HTTPException(status_code=503, detail={"status": "unavailable", "reason": str(exc)}) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"status": "invalid", "reason": str(exc)}) from exc
    return {"status": "indexed", "chunks_indexed": count, "documents_submitted": len(payload)}
