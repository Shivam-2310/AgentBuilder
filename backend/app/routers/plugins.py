"""Plugin listing routes."""

from fastapi import APIRouter

from app.plugins.registry import PluginRegistry

router = APIRouter(prefix="/plugins", tags=["Plugins"])


@router.get("")
async def list_plugins():
    """List all available agent type plugins."""
    plugins = PluginRegistry.list_all()
    return {
        "success": True,
        "data": plugins,
    }
