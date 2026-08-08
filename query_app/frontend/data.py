"""Typed data access and view models for the asset-status UI."""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TypedDict

from dagster_graphql_client import (
    AssetRecordsAssetRecordsOrErrorAssetRecordConnection,
    DagsterGraphQLClient,
)
from demo_api import client_headers, graphql_url
from partition_classifier import PartitionCategories, classify_asset_partitions


ASSET_PAGE_SIZE = 1_000


class AssetStatusRow(TypedDict):
    asset: str
    partition: str
    update_timestamp: str
    status: str
    skip_reason: str
    missing_files: str


@dataclass(frozen=True, slots=True)
class AssetOption:
    label: str
    path: tuple[str, ...]


class DagsterAssetsDataSource:
    """Load asset information through the generated synchronous client."""

    def list_assets(self) -> list[AssetOption]:
        with self._client() as client:
            paths = list(self._iter_asset_paths(client))
        return sorted(
            (AssetOption(label=" / ".join(path), path=tuple(path)) for path in paths),
            key=lambda asset: asset.label.casefold(),
        )

    def load_status_rows(self, asset_path: tuple[str, ...]) -> list[AssetStatusRow]:
        with self._client() as client:
            categories = classify_asset_partitions(client, asset_path)
        return rows_for_categories(categories)

    @staticmethod
    def _client() -> DagsterGraphQLClient:
        return DagsterGraphQLClient(url=graphql_url(), headers=client_headers())

    @staticmethod
    def _iter_asset_paths(
        client: DagsterGraphQLClient,
    ) -> Iterator[list[str]]:
        cursor: str | None = None
        while True:
            result = client.asset_records(
                cursor=cursor, limit=ASSET_PAGE_SIZE
            ).asset_records_or_error
            if not isinstance(
                result, AssetRecordsAssetRecordsOrErrorAssetRecordConnection
            ):
                raise RuntimeError(result.message)

            for asset in result.assets:
                yield asset.key.path

            next_cursor = result.cursor
            if not next_cursor or next_cursor == cursor:
                return
            cursor = next_cursor


def rows_for_categories(categories: PartitionCategories) -> list[AssetStatusRow]:
    """Flatten classified partitions into rows accepted by NiceGUI's table."""
    asset = " / ".join(categories.asset_key)
    skipped_details = {
        detail.partition: detail for detail in categories.skipped_details
    }
    rows: list[AssetStatusRow] = []

    for status, partitions in (
        ("materializing", categories.materializing),
        ("failed", categories.failed),
        ("skipped", categories.skipped),
        ("never-run", categories.never_run),
        ("materialized", categories.materialized),
    ):
        for partition in partitions:
            detail = skipped_details.get(partition)
            metadata = dict(detail.metadata) if detail else {}
            rows.append(
                {
                    "asset": asset,
                    "partition": partition,
                    "update_timestamp": (
                        _format_dagster_timestamp(detail.timestamp) if detail else ""
                    ),
                    "status": status,
                    "skip_reason": detail.reason if detail else "",
                    "missing_files": metadata.get("missing_files", ""),
                }
            )
    return rows


def _format_dagster_timestamp(value: str) -> str:
    """Format Dagster's millisecond event timestamp as UTC ISO-8601."""
    try:
        numeric = float(value)
    except ValueError:
        return value
    return datetime.fromtimestamp(numeric / 1_000, tz=UTC).isoformat(timespec="seconds")
