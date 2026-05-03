from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from datetime import datetime, timezone

from app.database import get_db
from app.models import Document

router = APIRouter()


class DocumentCreate(BaseModel):
    title: str
    content: str = ""


class DocumentUpdate(BaseModel):
    content: str
    version: int


@router.post("/")
async def create_document(doc: DocumentCreate, db: AsyncSession = Depends(get_db)):
    new_doc = Document(title=doc.title, content=doc.content)
    db.add(new_doc)
    await db.commit()
    await db.refresh(new_doc)
    return {"id": new_doc.id, "title": new_doc.title, "version": new_doc.version}


@router.get("/{doc_id}")
async def get_document(doc_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return {
        "id": doc.id,
        "title": doc.title,
        "content": doc.content,
        "version": doc.version,
    }


@router.put("/{doc_id}")
async def update_document(
    doc_id: int, body: DocumentUpdate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.version != body.version:
        raise HTTPException(
            status_code=409,
            detail={
                "error": "Conflict - document was modified by another user",
                "your_version": body.version,
                "current_version": doc.version,
            },
        )

    doc.content = body.content
    doc.version += 1
    doc.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(doc)
    return {
        "id": doc.id,
        "title": doc.title,
        "content": doc.content,
        "version": doc.version,
    }
