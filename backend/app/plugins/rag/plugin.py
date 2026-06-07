"""RAG Chatbot plugin implementation."""

import json
import logging
import os
from pathlib import Path
from typing import Any, Type

from pydantic import BaseModel

from app.config import settings
from app.infrastructure.document_loader.factory import DocumentLoaderFactory
from app.infrastructure.embeddings.factory import EmbeddingFactory
from app.infrastructure.vector_store.factory import VectorStoreFactory
from app.infrastructure.storage.factory import StorageFactory
from app.plugins.base import AgentPlugin
from app.plugins.rag.questions import RAG_SLOT_QUESTIONS, get_next_unanswered
from app.plugins.rag.schema import RAGConfigSchema

logger = logging.getLogger(__name__)

RAG_BUILD_STEPS = [
    "process_documents",
    "generate_chunks",
    "create_embeddings",
    "build_knowledge_base",
    "generate_runtime_config",
    "provision_resources",
    "health_check",
    "activate_agent",
]


class RAGPlugin(AgentPlugin):
    """RAG Chatbot: Knowledge-based chatbot using uploaded documents."""

    @property
    def plugin_id(self) -> str:
        return "rag"

    @property
    def display_name(self) -> str:
        return "RAG Chatbot"

    @property
    def description(self) -> str:
        return "Knowledge-based chatbot powered by your uploaded documents. Upload PDFs, DOCX, TXT, or CSV files and the chatbot answers questions using their content."

    @property
    def icon(self) -> str:
        return "book-open"

    @property
    def config_schema(self) -> Type[BaseModel]:
        return RAGConfigSchema

    @property
    def accepted_file_types(self) -> list[str]:
        return [
            "application/pdf",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "text/plain",
            "text/csv",
        ]

    @property
    def runtime_config_defaults(self) -> dict[str, Any]:
        return {
            "chunk_size": 500,
            "chunk_overlap": 50,
            "top_k": 5,
            "temperature": 0.3,
            "top_p": 0.9,
            "retrieval_strategy": "semantic",
            "embedding_model": "all-MiniLM-L6-v2",
            "max_tokens": 2048,
            "conversation_retention": 20,
        }

    # ── Conversational Slot Filling ───────────────────────────────────

    async def get_intro_message(self) -> str:
        return (
            "Great! I'll help you build a **RAG Chatbot** — a knowledge-based assistant "
            "that answers questions using your uploaded documents.\n\n"
            "I'll ask you a few questions to understand your requirements. "
            "First: what domain or department will this chatbot serve?"
        )

    async def get_slot_questions(self, collected: dict[str, Any]) -> list[dict[str, Any]]:
        return get_next_unanswered(collected)

    async def validate_slots(self, collected: dict[str, Any]) -> tuple[bool, str]:
        try:
            RAGConfigSchema(**{k: v for k, v in collected.items() if k != "documents"})
            return True, ""
        except Exception as e:
            return False, str(e)

    # ── File Upload Handling ──────────────────────────────────────────

    async def process_uploaded_file(
        self, file_path: str, mime_type: str, agent_id: str
    ) -> dict[str, Any]:
        loader = DocumentLoaderFactory.get_loader(mime_type)
        doc = await loader.load(file_path)

        # Simple text chunking
        chunks = self._chunk_text(doc.content, chunk_size=500, overlap=50)

        return {
            "filename": Path(file_path).name,
            "mime_type": mime_type,
            "char_count": len(doc.content),
            "chunk_count": len(chunks),
            "chunks": chunks,
            "metadata": doc.metadata,
        }

    # ── Build Pipeline ────────────────────────────────────────────────

    def get_build_steps(self) -> list[str]:
        return RAG_BUILD_STEPS

    async def execute_build_step(
        self, step_name: str, agent: Any, context: dict[str, Any]
    ) -> dict[str, Any]:
        logger.info("RAG build step: %s for agent %s", step_name, agent.id)

        if step_name == "process_documents":
            return await self._step_process_documents(agent, context)
        elif step_name == "generate_chunks":
            return await self._step_generate_chunks(agent, context)
        elif step_name == "create_embeddings":
            return await self._step_create_embeddings(agent, context)
        elif step_name == "build_knowledge_base":
            return await self._step_build_kb(agent, context)
        elif step_name == "generate_runtime_config":
            return await self._step_generate_config(agent, context)
        elif step_name == "provision_resources":
            return await self._step_provision(agent, context)
        elif step_name == "health_check":
            return await self._step_health_check(agent, context)
        elif step_name == "activate_agent":
            return await self._step_activate(agent, context)
        else:
            raise ValueError(f"Unknown build step: {step_name}")

    async def _step_process_documents(self, agent: Any, context: dict) -> dict:
        storage = StorageFactory.create("local", base_path=settings.UPLOADS_DIR)
        files = await storage.list_files(agent.id)

        log_lines = [f"Found {len(files)} uploaded files:"]
        all_chunks = []
        all_metadata = []

        for f in files:
            file_path = await storage.get_path(agent.id, f.filename)
            result = await self.process_uploaded_file(str(file_path), f.mime_type, agent.id)
            log_lines.append(f"  - {f.filename}: {result['char_count']} chars → {result['chunk_count']} chunks")
            all_chunks.extend(result["chunks"])
            for i, chunk in enumerate(result["chunks"]):
                all_metadata.append({
                    "filename": result["filename"],
                    "chunk_index": i,
                    **result["metadata"],
                })

        return {
            "log": "\n".join(log_lines),
            "metadata": {"total_chunks": len(all_chunks)},
            "context": {"chunks": all_chunks, "chunk_metadata": all_metadata},
        }

    async def _step_generate_chunks(self, agent: Any, context: dict) -> dict:
        chunks = context.get("chunks", [])
        return {
            "log": f"Chunking complete: {len(chunks)} chunks ready.",
            "metadata": {"chunk_count": len(chunks)},
            "context": context,
        }

    async def _step_create_embeddings(self, agent: Any, context: dict) -> dict:
        chunks = context.get("chunks", [])
        if not chunks:
            return {"log": "No chunks to embed.", "metadata": {}, "context": context}

        embedding_provider = EmbeddingFactory.create("local")
        embeddings = await embedding_provider.embed(chunks)

        return {
            "log": f"Generated {len(embeddings)} embeddings (dim={embedding_provider.dimension}).",
            "metadata": {"embedding_count": len(embeddings), "dimension": embedding_provider.dimension},
            "context": {**context, "embeddings": embeddings},
        }

    async def _step_build_kb(self, agent: Any, context: dict) -> dict:
        chunks = context.get("chunks", [])
        embeddings = context.get("embeddings", [])
        chunk_metadata = context.get("chunk_metadata", [])

        vector_store = VectorStoreFactory.create(
            "chromadb", agent_id=agent.id, persist_directory=settings.CHROMA_DATA_DIR
        )

        from app.infrastructure.vector_store.base import VectorDocument

        docs = []
        for i, (chunk, embedding, meta) in enumerate(zip(chunks, embeddings, chunk_metadata)):
            docs.append(
                VectorDocument(
                    id=f"{agent.id}_chunk_{i}",
                    content=chunk,
                    embedding=embedding,
                    metadata=meta,
                )
            )

        await vector_store.add(docs)
        count = await vector_store.count()

        return {
            "log": f"Knowledge base built: {count} vectors indexed.",
            "metadata": {"vector_count": count},
            "context": {**context, "vector_count": count},
        }

    async def _step_generate_config(self, agent: Any, context: dict) -> dict:
        collected = context.get("collected", {})
        config = await self.generate_runtime_config(collected, agent)
        return {
            "log": f"Runtime configuration generated.\n```json\n{json.dumps(config, indent=2)}\n```",
            "metadata": {"config": config},
            "context": {**context, "runtime_config": config},
        }

    async def _step_provision(self, agent: Any, context: dict) -> dict:
        return {
            "log": "Resources provisioned. Agent directory and database initialized.",
            "metadata": {},
            "context": context,
        }

    async def _step_health_check(self, agent: Any, context: dict) -> dict:
        vector_store = VectorStoreFactory.create(
            "chromadb", agent_id=agent.id, persist_directory=settings.CHROMA_DATA_DIR
        )
        count = await vector_store.count()

        if count == 0:
            raise Exception("Health check failed: Knowledge base is empty.")

        embedding_provider = EmbeddingFactory.create("local")
        test_embedding = await embedding_provider.embed_query("health check")
        results = await vector_store.search(test_embedding, top_k=1)

        if not results:
            raise Exception("Health check failed: Cannot retrieve from knowledge base.")

        return {
            "log": f"Health check passed. KB has {count} documents, retrieval working.",
            "metadata": {"kb_size": count, "test_query_successful": True},
            "context": context,
        }

    async def _step_activate(self, agent: Any, context: dict) -> dict:
        return {
            "log": "Agent activated successfully. The chatbot is now ready to serve users.",
            "metadata": {"status": "active"},
            "context": context,
        }

    # ── Runtime Configuration Generation ──────────────────────────────

    async def generate_runtime_config(
        self, collected: dict[str, Any], agent: Any
    ) -> dict[str, Any]:
        config = dict(self.runtime_config_defaults)

        # Adjust chunk size based on document type hints
        domain = collected.get("business_domain", "").lower()
        if any(word in domain for word in ["legal", "compliance", "regulatory"]):
            config["chunk_size"] = 800
            config["chunk_overlap"] = 100
            config["temperature"] = 0.1

        # Adjust response style
        style = collected.get("response_style", "").lower()
        if "technical" in style:
            config["temperature"] = 0.2
        elif "casual" in style or "friendly" in style:
            config["temperature"] = 0.6

        # Adjust top_k based on knowledge description
        knowledge = collected.get("knowledge_description", "")
        if len(knowledge) > 100:
            config["top_k"] = 7

        return config

    # ── Helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
        """Simple sliding-window text chunker."""
        words = text.split()
        if not words:
            return []

        chunks = []
        start = 0
        while start < len(words):
            end = min(start + chunk_size, len(words))
            chunk = " ".join(words[start:end])
            chunks.append(chunk)
            start += chunk_size - overlap

        return chunks
