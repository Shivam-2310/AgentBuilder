"""NL2SQL-specific configuration schema."""

from typing import Optional

from pydantic import BaseModel, Field


class NL2SQLConfigSchema(BaseModel):
    """Configuration schema for NL2SQL agents."""

    database_description: str = Field(
        ..., description="What does this database contain? What business domain?"
    )
    target_audience: str = Field(
        ..., description="Who will be querying this database?"
    )
    response_style: str = Field(
        default="professional",
        description="Preferred response style",
    )
    max_query_rows: int = Field(
        default=100,
        description="Maximum rows to return per query",
    )
    allowed_tables: Optional[str] = Field(
        default=None,
        description="Specific tables to expose (comma-separated). Leave empty for all.",
    )
