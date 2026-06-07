"""Plugin Pydantic schemas."""

from pydantic import BaseModel


class PluginInfo(BaseModel):
    plugin_id: str
    display_name: str
    description: str
    version: str
    icon: str
    accepted_file_types: list[str]


class PluginListResponse(BaseModel):
    success: bool = True
    data: list[PluginInfo]
