"""Tests for plugin system."""

import pytest

from app.plugins.registry import PluginRegistry, PluginNotFoundError
from app.plugins.base import AgentPlugin


@pytest.mark.anyio
async def test_plugin_discovery():
    """Test that plugins are discovered at startup."""
    PluginRegistry.reset()
    PluginRegistry.discover()

    plugins = PluginRegistry.list_all()
    assert len(plugins) >= 2  # At least RAG and NL2SQL

    plugin_ids = [p["plugin_id"] for p in plugins]
    assert "rag" in plugin_ids
    assert "nl2sql" in plugin_ids


@pytest.mark.anyio
async def test_get_rag_plugin():
    """Test getting the RAG plugin."""
    PluginRegistry.reset()
    PluginRegistry.discover()

    plugin = PluginRegistry.get("rag")
    assert plugin.plugin_id == "rag"
    assert plugin.display_name == "RAG Chatbot"
    assert len(plugin.accepted_file_types) >= 3  # PDF, DOCX, TXT, CSV


@pytest.mark.anyio
async def test_get_nl2sql_plugin():
    """Test getting the NL2SQL plugin."""
    PluginRegistry.reset()
    PluginRegistry.discover()

    plugin = PluginRegistry.get("nl2sql")
    assert plugin.plugin_id == "nl2sql"
    assert plugin.display_name == "NL2SQL Agent"
    assert ".db" in str(plugin.accepted_file_types).lower() or "sqlite" in str(plugin.accepted_file_types).lower()


@pytest.mark.anyio
async def test_plugin_not_found():
    """Test that requesting an unknown plugin raises."""
    PluginRegistry.reset()
    PluginRegistry.discover()

    with pytest.raises(PluginNotFoundError):
        PluginRegistry.get("nonexistent_plugin")


@pytest.mark.anyio
async def test_rag_intro_message():
    """Test RAG plugin intro message."""
    PluginRegistry.reset()
    PluginRegistry.discover()

    plugin = PluginRegistry.get("rag")
    msg = await plugin.get_intro_message()
    assert "RAG" in msg
    assert "document" in msg.lower()


@pytest.mark.anyio
async def test_rag_slot_questions():
    """Test RAG slot filling questions."""
    PluginRegistry.reset()
    PluginRegistry.discover()

    plugin = PluginRegistry.get("rag")
    questions = await plugin.get_slot_questions({})
    assert len(questions) == 1
    assert questions[0]["field"] == "business_domain"

    # After answering first question
    questions = await plugin.get_slot_questions({"business_domain": "HR"})
    assert len(questions) == 1
    assert questions[0]["field"] == "knowledge_description"


@pytest.mark.anyio
async def test_rag_all_slots_filled():
    """Test that when all slots are filled, no more questions returned."""
    PluginRegistry.reset()
    PluginRegistry.discover()

    plugin = PluginRegistry.get("rag")
    questions = await plugin.get_slot_questions({
        "business_domain": "HR",
        "knowledge_description": "Employee handbook",
        "target_audience": "Employees",
        "response_style": "Professional & Formal",
        "include_citations": True,
        "documents": ["handbook.pdf"],
    })
    assert len(questions) == 0  # All done


@pytest.mark.anyio
async def test_nl2sql_slot_questions():
    """Test NL2SQL slot filling questions."""
    PluginRegistry.reset()
    PluginRegistry.discover()

    plugin = PluginRegistry.get("nl2sql")
    questions = await plugin.get_slot_questions({})
    assert len(questions) == 1
    assert questions[0]["field"] == "database_description"


@pytest.mark.anyio
async def test_rag_build_steps():
    """Test RAG build steps."""
    PluginRegistry.reset()
    PluginRegistry.discover()

    plugin = PluginRegistry.get("rag")
    steps = plugin.get_build_steps()
    assert len(steps) >= 5
    assert "process_documents" in steps
    assert "create_embeddings" in steps
    assert "build_knowledge_base" in steps


@pytest.mark.anyio
async def test_runtime_config_generation():
    """Test auto-generation of runtime config from business requirements."""
    PluginRegistry.reset()
    PluginRegistry.discover()

    plugin = PluginRegistry.get("rag")
    config = await plugin.generate_runtime_config({
        "business_domain": "Legal Compliance",
        "knowledge_description": "Regulatory documents and policies",
        "response_style": "Professional & Formal",
    }, agent=None)

    assert config["chunk_size"] == 800  # Legal domain gets larger chunks
    assert config["temperature"] == 0.1  # Legal → low temperature
    assert "top_k" in config
