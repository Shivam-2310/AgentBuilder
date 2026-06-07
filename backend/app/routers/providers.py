"""Provider management routes."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.infrastructure.llm.factory import LLMFactory
from app.models.user import User
from app.services.provider_service import ProviderService

router = APIRouter(prefix="/providers", tags=["Providers"])


class ProviderCreate(BaseModel):
    provider: str = Field(..., description="Provider name: deepseek, openai")
    display_name: str = Field(..., min_length=1, max_length=255)
    api_key: str = Field(..., min_length=1)


class ProviderTest(BaseModel):
    provider: str
    api_key: str


@router.get("")
async def list_providers(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List user's configured LLM providers."""
    service = ProviderService(db)
    providers = await service.list_providers(current_user.id)
    return {
        "success": True,
        "data": [
            {
                "id": p.id,
                "provider": p.provider,
                "display_name": p.display_name,
                "is_active": p.is_active,
                "created_at": p.created_at.isoformat(),
            }
            for p in providers
        ],
    }


@router.post("", status_code=201)
async def add_provider(
    body: ProviderCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a new LLM provider configuration."""
    service = ProviderService(db)
    try:
        config = await service.add_provider(
            user_id=current_user.id,
            provider=body.provider,
            display_name=body.display_name,
            api_key=body.api_key,
        )
        return {
            "success": True,
            "message": "Provider added",
            "data": {
                "id": config.id,
                "provider": config.provider,
                "display_name": config.display_name,
                "is_active": config.is_active,
            },
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{provider_id}")
async def delete_provider(
    provider_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a provider configuration."""
    service = ProviderService(db)
    try:
        await service.delete_provider(provider_id, current_user.id)
        return {"success": True, "message": "Provider deleted"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/test")
async def test_provider(
    body: ProviderTest,
    current_user: User = Depends(get_current_user),
):
    """Test an LLM provider connection."""
    try:
        provider = LLMFactory.create(provider=body.provider, api_key=body.api_key)
        response = await provider.generate([{"role": "user", "content": "Hello, respond with just 'OK'."}])
        await provider.close()
        return {
            "success": True,
            "message": f"Connection successful. Model: {response.model}",
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Connection failed: {e}",
        }
