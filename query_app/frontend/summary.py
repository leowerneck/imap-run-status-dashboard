"""Asset-name parsing and status aggregation for the summary view."""

from collections import Counter
from collections.abc import Iterable
from typing import TypedDict

from .data import AssetStatusRow


SUMMARY_DIMENSIONS = ("instrument", "data_level", "descriptor", "missing_file")
SUMMARY_STATUSES = (
    "materialized",
    "materializing",
    "failed",
    "skipped",
    "not-run",
    "not-found",
)


class SummaryRow(TypedDict):
    row_id: str
    instrument: str | None
    data_level: str | None
    descriptor: str
    missing_file: str
    materialized: int
    materializing: int
    failed: int
    skipped: int
    not_run: int
    not_found: int


def parse_asset_name(asset: str) -> tuple[str | None, str | None, str]:
    """Parse ``instrument_datalevel_descriptor`` asset names."""
    parts = asset.split("_", 2)
    if len(parts) != 3 or not all(parts):
        return None, None, asset
    return parts[0], parts[1], parts[2]


def summarize_status_rows(
    rows: Iterable[AssetStatusRow],
    enabled_dimensions: set[str],
) -> list[SummaryRow]:
    """Count statuses for each enabled asset-name dimension."""
    grouped: dict[
        tuple[str | None, str | None, str | None, str | None], Counter[str]
    ] = {}
    for row in rows:
        instrument, data_level, descriptor = parse_asset_name(row["asset"])
        values: tuple[str | None, str | None, str | None, str | None] = (
            instrument if "instrument" in enabled_dimensions else None,
            data_level if "data_level" in enabled_dimensions else None,
            descriptor if "descriptor" in enabled_dimensions else None,
            row["missing_file"] if "missing_file" in enabled_dimensions else None,
        )
        grouped.setdefault(values, Counter())[row["status"]] += 1

    result: list[SummaryRow] = []
    for (instrument, data_level, descriptor, missing_file), counts in grouped.items():
        labels = tuple(value if value is not None else "All" for value in (
            instrument,
            data_level,
            descriptor,
            missing_file,
        ))
        result.append(
            {
                "row_id": "\0".join(labels),
                "instrument": instrument,
                "data_level": data_level,
                "descriptor": descriptor or "",
                "missing_file": missing_file or "",
                "materialized": counts["materialized"],
                "materializing": counts["materializing"],
                "failed": counts["failed"],
                "skipped": counts["skipped"],
                "not_run": counts["not-run"],
                "not_found": counts["not-found"],
            }
        )
    return result
