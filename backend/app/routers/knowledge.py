"""Knowledge base and document management routes."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.services.agent_service import AgentService
from app.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/agents/{agent_id}/knowledge", tags=["Knowledge"])


@router.get("")
async def get_knowledge_status(
    agent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get knowledge base status and stats for an agent."""
    agent_service = AgentService(db)
    agent = await agent_service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    service = KnowledgeService(db)
    stats = await service.get_kb_stats(agent_id)
    return {"success": True, "data": stats}


@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_document(
    agent_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload a document to the agent's knowledge base."""
    agent_service = AgentService(db)
    agent = await agent_service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    # Validate file type — documents (RAG) + databases (NL2SQL)
    document_mime_types = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "text/plain",
        "text/csv",
    ]
    document_extensions = [".pdf", ".docx", ".txt", ".csv"]
    database_extensions = [".db", ".sqlite", ".sqlite3", ".sqlite3"]
    database_mime_types = [
        "application/x-sqlite3",
        "application/octet-stream",
        "application/vnd.sqlite3",
    ]

    content_type = (file.content_type or "").lower()
    filename_lower = file.filename.lower()

    is_document = (
        content_type in document_mime_types
        or any(filename_lower.endswith(ext) for ext in document_extensions)
    )
    is_database = (
        content_type in database_mime_types
        or any(filename_lower.endswith(ext) for ext in database_extensions)
    )

    if not is_document and not is_database:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {content_type}. Supported: PDF, DOCX, TXT, CSV, DB, SQLite",
        )

    service = KnowledgeService(db)
    doc = await service.upload_document(
        agent_id=agent_id,
        file=file.file,
        filename=file.filename,
        mime_type=content_type,
    )

    return {
        "success": True,
        "message": "Document uploaded",
        "data": {
            "id": doc.id,
            "filename": doc.filename,
            "mime_type": doc.mime_type,
            "file_size_bytes": doc.file_size_bytes,
            "status": doc.status,
        },
    }


@router.get("/documents")
async def list_documents(
    agent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all documents in the agent's knowledge base."""
    agent_service = AgentService(db)
    agent = await agent_service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    service = KnowledgeService(db)
    docs = await service.get_documents(agent_id)

    return {
        "success": True,
        "data": [
            {
                "id": d.id,
                "filename": d.filename,
                "mime_type": d.mime_type,
                "file_size_bytes": d.file_size_bytes,
                "status": d.status,
                "chunk_count": d.chunk_count,
                "version": d.version,
                "created_at": d.created_at.isoformat(),
            }
            for d in docs
        ],
    }


@router.delete("/documents/{document_id}")
async def delete_document(
    agent_id: str,
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a document from the agent's knowledge base."""
    agent_service = AgentService(db)
    agent = await agent_service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    service = KnowledgeService(db)
    await service.delete_document(agent_id, document_id)
    return {"success": True, "message": "Document deleted"}


@router.post("/reindex")
async def reindex_knowledge(
    agent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Re-index all documents in the knowledge base."""
    # For now, just trigger a build which reprocesses everything
    from app.services.build_service import BuildService
    agent_service = AgentService(db)
    agent = await agent_service.repo.get_by_id(agent_id)
    if not agent or agent.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Agent not found")

    build_service = BuildService(db)
    job = await build_service.start_build(agent_id, triggered_by="reindex")

    return {
        "success": True,
        "message": "Re-index started",
        "build_job_id": job.id,
    }
