"""Branding Pydantic schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class BrandingUpdate(BaseModel):
    agent_name: Optional[str] = Field(None, min_length=1, max_length=255)
    brand_name: Optional[str] = Field(None, min_length=1, max_length=255)
    logo_url: Optional[str] = Field(None, max_length=1000)
    avatar_url: Optional[str] = Field(None, max_length=1000)
    primary_color: Optional[str] = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")
    secondary_color: Optional[str] = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")
    background_color: Optional[str] = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")
    font_family: Optional[str] = None
    welcome_message: Optional[str] = Field(None, max_length=2000)
    placeholder_text: Optional[str] = Field(None, max_length=500)
    bubble_style: Optional[str] = Field(None, pattern=r"^(rounded|square|minimal)$")
    dark_mode: Optional[bool] = None
    custom_css: Optional[str] = Field(None, max_length=10000)


class BrandingOut(BaseModel):
    id: str
    agent_id: str
    agent_name: str
    brand_name: str
    logo_url: Optional[str] = None
    avatar_url: Optional[str] = None
    primary_color: str
    secondary_color: str
    background_color: str
    font_family: str
    welcome_message: str
    placeholder_text: str
    bubble_style: str
    dark_mode: bool
    custom_css: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
