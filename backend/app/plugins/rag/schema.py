"""RAG-specific configuration schema."""

from typing import Optional

from pydantic import BaseModel, Field


class RAGConfigSchema(BaseModel):
    """Configuration schema for RAG chatbot agents."""

    business_domain: str = Field(
        ..., description="What domain/department will this chatbot serve?"
    )
    knowledge_description: str = Field(
        ..., description="What types of documents/knowledge will the chatbot use?"
    )
    target_audience: str = Field(
        ..., description="Who will be using this chatbot? (employees, customers, etc.)"
    )
    response_style: str = Field(
        default="professional",
        description="Preferred response style",
    )
    language: str = Field(
        default="english",
        description="Primary language for responses",
    )
    max_response_length: str = Field(
        default="medium",
        description="Preferred response length: short, medium, or detailed",
    )
    include_citations: bool = Field(
        default=True,
        description="Should responses include source citations?",
    )
    access_restrictions: Optional[str] = Field(
        default=None,
        description="Any access restrictions or compliance requirements?",
    )
    branding_notes: Optional[str] = Field(
        default=None,
        description="Branding preferences for the chatbot",
    )
