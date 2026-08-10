"""SQLModel tables and validated documents for application-owned data."""

from datetime import UTC, datetime, timedelta
from typing import Literal

from sqlalchemy import JSON, Column
from pydantic import BaseModel, Field as PydanticField, field_validator
from sqlmodel import Field, SQLModel


class ColumnFilterSettings(BaseModel):
    """Persisted state for one table-column filter."""

    mode: Literal["pattern", "regex", "one_of", "empty", "not_empty"]
    value: str | list[str]


StatusName = Literal[
    "materialized",
    "materializing",
    "failed",
    "skipped",
    "not-run",
    "not-found",
]


class AppSettingsState(BaseModel):
    """Validated, versionable dashboard settings document."""

    column_filters: dict[str, ColumnFilterSettings] = PydanticField(
        default_factory=dict
    )
    sort_column: Literal[
        "",
        "asset",
        "instrument",
        "data_level",
        "descriptor",
        "partition",
        "update_timestamp",
        "status",
        "tags",
        "notes",
        "skip_reason",
        "missing_file",
        "missing_files",
    ] = "instrument"
    sort_descending: bool = False
    visible_statuses: list[StatusName] = PydanticField(
        default_factory=lambda: [
            "materialized",
            "materializing",
            "failed",
            "skipped",
            "not-found",
        ]
    )
    start_mode: Literal[
        "days_1",
        "days_2",
        "days_3",
        "days_7",
        "days_14",
        "days_30",
        "custom_days",
        "custom_date",
    ] = "days_3"
    end_mode: Literal["now", "custom"] = "now"
    custom_days_before: float = 3.0
    custom_start: datetime = PydanticField(
        default_factory=lambda: datetime.now(UTC) - timedelta(days=3)
    )
    custom_end: datetime = PydanticField(default_factory=lambda: datetime.now(UTC))
    timestamp_filtering: Literal[
        "active_only", "active_or_partition", "partition_only"
    ] = "active_only"
    show_unpartitioned_assets: bool = False
    view_mode: Literal["all_rows", "summary"] = "all_rows"
    summary_column_filters: dict[str, ColumnFilterSettings] = PydanticField(
        default_factory=dict
    )
    summary_sort_column: Literal[
        "",
        "instrument",
        "data_level",
        "descriptor",
        "missing_file",
        "materialized",
        "materializing",
        "failed",
        "skipped",
        "not_run",
        "not_found",
    ] = "instrument"
    summary_sort_descending: bool = False
    summary_group_dimensions: list[
        Literal["instrument", "data_level", "descriptor", "missing_file"]
    ] = PydanticField(
        default_factory=lambda: [
            "instrument",
            "data_level",
            "descriptor",
            "missing_file",
        ]
    )


class AppSettings(SQLModel, table=True):
    """Named dashboard settings profile stored as a JSON document."""

    id: int | None = Field(default=None, primary_key=True)
    profile: str = Field(index=True, unique=True)
    schema_version: int = 1
    settings: dict[str, object] = Field(
        default_factory=dict,
        sa_column=Column(JSON, nullable=False),
    )
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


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
