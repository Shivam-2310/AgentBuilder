"""Tests for authentication endpoints."""

import pytest


@pytest.mark.anyio
async def test_register_user(client):
    """Test user registration."""
    response = await client.post("/api/v1/auth/register", json={
        "email": "test@example.com",
        "username": "testuser",
        "password": "securepassword123",
        "full_name": "Test User",
    })
    assert response.status_code == 201
    data = response.json()
    assert data["success"] is True
    assert data["data"]["email"] == "test@example.com"
    assert data["data"]["username"] == "testuser"


@pytest.mark.anyio
async def test_register_duplicate_email(client):
    """Test duplicate email registration fails."""
    await client.post("/api/v1/auth/register", json={
        "email": "dup@example.com",
        "username": "user1",
        "password": "securepassword123",
    })
    response = await client.post("/api/v1/auth/register", json={
        "email": "dup@example.com",
        "username": "user2",
        "password": "securepassword123",
    })
    assert response.status_code == 409


@pytest.mark.anyio
async def test_login_user(client):
    """Test user login returns tokens."""
    # Register
    await client.post("/api/v1/auth/register", json={
        "email": "login@example.com",
        "username": "loginuser",
        "password": "securepassword123",
    })
    # Login
    response = await client.post("/api/v1/auth/login", json={
        "email": "login@example.com",
        "password": "securepassword123",
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.anyio
async def test_login_invalid_password(client):
    """Test login with wrong password fails."""
    await client.post("/api/v1/auth/register", json={
        "email": "wrong@example.com",
        "username": "wronguser",
        "password": "securepassword123",
    })
    response = await client.post("/api/v1/auth/login", json={
        "email": "wrong@example.com",
        "password": "wrongpassword",
    })
    assert response.status_code == 401


@pytest.mark.anyio
async def test_get_profile(client):
    """Test getting user profile with auth token."""
    # Register + login
    await client.post("/api/v1/auth/register", json={
        "email": "profile@example.com",
        "username": "profileuser",
        "password": "securepassword123",
    })
    login_res = await client.post("/api/v1/auth/login", json={
        "email": "profile@example.com",
        "password": "securepassword123",
    })
    token = login_res.json()["access_token"]

    # Get profile
    response = await client.get("/api/v1/users/me", headers={
        "Authorization": f"Bearer {token}",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["email"] == "profile@example.com"


@pytest.mark.anyio
async def test_health_check(client):
    """Test health check endpoint."""
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "plugins_loaded" in data
