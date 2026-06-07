"""Base RAG (Retrieval-Augmented Generation) crew template."""

import logging
from typing import Any

from crewai import Process

from app.crews.base import BaseCrew

logger = logging.getLogger(__name__)


class BaseRAGCrew(BaseCrew):
    """Template for RAG chatbot crews.

    Provides a standard retrieval + response generation crew.
    Concrete RAG plugins can extend this and add custom tools/agents.
    """

    def __init__(
        self,
        agent_config: dict[str, Any],
        runtime_config: dict[str, Any],
        vector_store: Any = None,
        embedding_fn: Any = None,
        api_key: str | None = None,
    ) -> None:
        super().__init__(agent_config, runtime_config, api_key)
        self.vector_store = vector_store
        self.embedding_fn = embedding_fn

    def _get_retrieved_context(self, query: str) -> str:
        """Retrieve relevant context from the vector store."""
        if self.vector_store is None or self.embedding_fn is None:
            return ""

        import asyncio

        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures

                future = concurrent.futures.Future()

                async def _retrieve():
                    try:
                        return await self._async_retrieve(query)
                    except Exception as e:
                        future.set_exception(e)
                        return ""

                # Can't run async in running loop without nesting
                # Fall back to empty context
                logger.warning("Cannot run async retrieve in running event loop")
                return ""
            else:
                return loop.run_until_complete(self._async_retrieve(query))
        except RuntimeError:
            loop = asyncio.new_event_loop()
            try:
                return loop.run_until_complete(self._async_retrieve(query))
            finally:
                loop.close()

    async def _async_retrieve(self, query: str) -> str:
        """Async retrieval of relevant context."""
        try:
            query_embedding = await self.embedding_fn.embed_query(query)
            results = await self.vector_store.search(
                query_embedding, top_k=self.runtime_config.get("top_k", 5)
            )
            if not results:
                return "No relevant documents found."

            context_parts = []
            for i, result in enumerate(results):
                source = result.metadata.get("source", "Unknown")
                context_parts.append(
                    f"[Source {i + 1}: {source}]\n{result.content}"
                )
            return "\n\n---\n\n".join(context_parts)
        except Exception as e:
            logger.error("Retrieval failed: %s", e)
            return "Error retrieving context."

    def build_crew(self) -> Any:
        """Build a standard RAG crew with Retriever + Responder."""
        retriever = self.create_agent(
            role="Knowledge Retriever",
            goal=(
                "Retrieve the most relevant information from the knowledge base "
                "to answer the user's question accurately."
            ),
            backstory=(
                "You are an expert at searching through documents and finding "
                "exactly the right information. You always cite your sources."
            ),
        )

        responder = self.create_agent(
            role="Response Generator",
            goal=(
                "Generate helpful, accurate, and natural responses based on "
                "the retrieved context. Always cite sources when applicable."
            ),
            backstory=(
                "You are a skilled communicator who excels at synthesizing "
                "information and presenting it clearly. You never make up "
                "information — if the context doesn't contain the answer, "
                "you say so honestly."
            ),
        )

        retrieve_task = self.create_task(
            description=(
                "Search the knowledge base for information relevant to: {query}\n\n"
                "Find the most relevant documents and extract key information."
            ),
            expected_output="Relevant document excerpts with source citations",
            agent=retriever,
        )

        respond_task = self.create_task(
            description=(
                "Using the retrieved context, generate a helpful response to: {query}\n\n"
                "Context: {retrieved_context}\n\n"
                "Instructions:\n"
                "1. Answer based ONLY on the provided context\n"
                "2. Cite sources when referencing specific information\n"
                "3. If the context doesn't contain the answer, say so\n"
                "4. Be conversational and helpful"
            ),
            expected_output="A helpful, cited response to the user's question",
            agent=responder,
        )

        return self.build_crew(
            agents=[retriever, responder],
            tasks=[retrieve_task, respond_task],
            process=Process.sequential,
        )

    def kickoff(self, inputs: dict[str, Any] | None = None) -> str:
        """Run the RAG crew."""
        crew = self.build_crew()
        return crew.kickoff(inputs=inputs)
