"""Tests for agent CRUD endpoints."""

import pytest


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def _register_and_login(client, email: str, username: str) -> str:
    await client.post("/api/v1/auth/register", json={
        "email": email,
        "username": username,
        "password": "securepassword123",
    })
    res = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "securepassword123",
    })
    return res.json()["access_token"]


@pytest.mark.anyio
async def test_create_agent(client):
    """Test creating a new agent."""
    token = await _register_and_login(client, "agent@test.com", "agentuser")

    response = await client.post("/api/v1/agents", json={
        "name": "My Test Agent",
        "agent_type": "rag",
    }, headers=_auth_headers(token))

    assert response.status_code == 201
    data = response.json()
    agent = data["data"]
    assert agent["name"] == "My Test Agent"
    assert agent["agent_type"] == "rag"
    assert agent["status"] == "draft"
    assert agent["slug"] == "my-test-agent"
    assert agent["public_url"] == "/chat/my-test-agent"


@pytest.mark.anyio
async def test_list_agents(client):
    """Test listing user's agents."""
    token = await _register_and_login(client, "list@test.com", "listuser")

    # Create two agents
    await client.post("/api/v1/agents", json={
        "name": "Agent One", "agent_type": "rag",
    }, headers=_auth_headers(token))
    await client.post("/api/v1/agents", json={
        "name": "Agent Two", "agent_type": "nl2sql",
    }, headers=_auth_headers(token))

    response = await client.get("/api/v1/agents", headers=_auth_headers(token))
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    assert len(data["data"]) == 2


@pytest.mark.anyio
async def test_list_agents_with_filters(client):
    """Test agent listing with type filter."""
    token = await _register_and_login(client, "filter@test.com", "filteruser")

    await client.post("/api/v1/agents", json={
        "name": "RAG Agent", "agent_type": "rag",
    }, headers=_auth_headers(token))
    await client.post("/api/v1/agents", json={
        "name": "SQL Agent", "agent_type": "nl2sql",
    }, headers=_auth_headers(token))

    response = await client.get("/api/v1/agents?type=rag", headers=_auth_headers(token))
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["data"][0]["agent_type"] == "rag"


@pytest.mark.anyio
async def test_get_agent(client):
    """Test getting a single agent."""
    token = await _register_and_login(client, "get@test.com", "getuser")

    create_res = await client.post("/api/v1/agents", json={
        "name": "Get Test Agent", "agent_type": "rag",
    }, headers=_auth_headers(token))
    agent_id = create_res.json()["data"]["id"]

    response = await client.get(f"/api/v1/agents/{agent_id}", headers=_auth_headers(token))
    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Get Test Agent"


@pytest.mark.anyio
async def test_update_agent(client):
    """Test updating an agent."""
    token = await _register_and_login(client, "update@test.com", "updateuser")

    create_res = await client.post("/api/v1/agents", json={
        "name": "Original Name", "agent_type": "rag",
    }, headers=_auth_headers(token))
    agent_id = create_res.json()["data"]["id"]

    response = await client.patch(f"/api/v1/agents/{agent_id}", json={
        "name": "Updated Name",
        "description": "Updated description",
    }, headers=_auth_headers(token))

    assert response.status_code == 200
    agent = response.json()["data"]
    assert agent["name"] == "Updated Name"
    assert agent["slug"] == "updated-name"
    assert agent["description"] == "Updated description"


@pytest.mark.anyio
async def test_delete_agent(client):
    """Test deleting an agent."""
    token = await _register_and_login(client, "delete@test.com", "deleteuser")

    create_res = await client.post("/api/v1/agents", json={
        "name": "Delete Me", "agent_type": "rag",
    }, headers=_auth_headers(token))
    agent_id = create_res.json()["data"]["id"]

    delete_res = await client.delete(f"/api/v1/agents/{agent_id}", headers=_auth_headers(token))
    assert delete_res.status_code == 200

    get_res = await client.get(f"/api/v1/agents/{agent_id}", headers=_auth_headers(token))
    assert get_res.status_code == 404


@pytest.mark.anyio
async def test_clone_agent(client):
    """Test cloning an agent."""
    token = await _register_and_login(client, "clone@test.com", "cloneuser")

    create_res = await client.post("/api/v1/agents", json={
        "name": "Clone Source", "agent_type": "rag",
    }, headers=_auth_headers(token))
    agent_id = create_res.json()["data"]["id"]

    clone_res = await client.post(f"/api/v1/agents/{agent_id}/clone", headers=_auth_headers(token))
    assert clone_res.status_code == 201
    agent = clone_res.json()["data"]
    assert "Copy" in agent["name"]
    assert agent["id"] != agent_id
    assert agent["slug"] != create_res.json()["data"]["slug"]


@pytest.mark.anyio
async def test_disable_enable_agent(client):
    """Test that transition validation works — draft cannot be disabled."""
    token = await _register_and_login(client, "toggle@test.com", "toggleuser")

    create_res = await client.post("/api/v1/agents", json={
        "name": "Toggle Agent", "agent_type": "rag",
    }, headers=_auth_headers(token))
    agent_id = create_res.json()["data"]["id"]

    # Draft → Disabled is an invalid transition (must be Active first)
    disable_res = await client.post(f"/api/v1/agents/{agent_id}/disable", headers=_auth_headers(token))
    assert disable_res.status_code == 400  # Invalid transition → Bad Request
    assert "Invalid transition" in disable_res.json()["detail"]


@pytest.mark.anyio
async def test_unauthorized_access(client):
    """Test that user A cannot access user B's agent."""
    token_a = await _register_and_login(client, "usera@test.com", "usera")
    token_b = await _register_and_login(client, "userb@test.com", "userb")

    create_res = await client.post("/api/v1/agents", json={
        "name": "User A Agent", "agent_type": "rag",
    }, headers=_auth_headers(token_a))
    agent_id = create_res.json()["data"]["id"]

    # User B tries to access User A's agent
    response = await client.get(f"/api/v1/agents/{agent_id}", headers=_auth_headers(token_b))
    assert response.status_code == 404


@pytest.mark.anyio
async def test_export_agent(client):
    """Test exporting an agent configuration."""
    token = await _register_and_login(client, "export@test.com", "exportuser")

    create_res = await client.post("/api/v1/agents", json={
        "name": "Export Agent", "agent_type": "rag",
    }, headers=_auth_headers(token))
    agent_id = create_res.json()["data"]["id"]

    response = await client.get(f"/api/v1/agents/{agent_id}/export", headers=_auth_headers(token))
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["agent"]["name"] == "Export Agent"
    assert data["agent"]["agent_type"] == "rag"
    assert "branding" in data
    assert "runtime_config" in data
