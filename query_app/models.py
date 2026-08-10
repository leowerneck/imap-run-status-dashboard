"""SQLModel tables for application-owned metadata."""

from sqlalchemy import JSON, Column
from pydantic import field_validator
from sqlmodel import Field, SQLModel


class AttemptMetadata(SQLModel, table=True):
    """User-managed metadata attached to a Dagster asset attempt."""

    id: int | None = Field(default=None, primary_key=True)
    dg_atttempt_id: str = Field(index=True)
    tags: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSON, nullable=False),
    )
    notes: str = ""

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, tags: list[str]) -> list[str]:
        """Reject delimiters that would make tags ambiguous in text controls."""
        invalid = [tag for tag in tags if ";" in tag or any(map(str.isspace, tag))]
        if invalid:
            raise ValueError("tags must not contain whitespace or semicolons")
        return tags

    @property
    def tags_str(self) -> str:
        return "; ".join(self.tags)

    @classmethod
    def parse_tags_str(cls, tags_str: str) -> list[str]:
        return [tag.strip() for tag in tags_str.split(";") if tag.strip()]
