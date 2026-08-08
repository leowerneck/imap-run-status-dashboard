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
    row_id: str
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
    is_partitioned: bool | None
    latest_materialization_timestamp: str | None


class DagsterAssetsDataSource:
    """Load asset information through the generated synchronous client."""

    def list_assets(self) -> list[AssetOption]:
        with self._client() as client:
            assets = {
                tuple(node.asset_key.path): AssetOption(
                    label=" / ".join(node.asset_key.path),
                    path=tuple(node.asset_key.path),
                    is_partitioned=node.is_partitioned,
                    latest_materialization_timestamp=(
                        node.asset_materializations[0].timestamp
                        if node.asset_materializations
                        else None
                    ),
                )
                for node in client.all_asset_definitions().asset_nodes
            }
            for path in self._iter_asset_record_paths(client):
                key = tuple(path)
                assets.setdefault(
                    key,
                    AssetOption(
                        label=" / ".join(path),
                        path=key,
                        is_partitioned=None,
                        latest_materialization_timestamp=None,
                    ),
                )
        return sorted(
            assets.values(),
            key=lambda asset: asset.label.casefold(),
        )

    def load_status_rows(self, asset: AssetOption) -> list[AssetStatusRow]:
        if asset.is_partitioned is not True:
            return rows_for_unpartitioned_asset(asset)
        with self._client() as client:
            categories = classify_asset_partitions(client, asset.path)
        return rows_for_categories(categories)

    def load_all_status_rows(
        self, assets: tuple[AssetOption, ...]
    ) -> list[AssetStatusRow]:
        """Classify multiple assets while reusing one HTTP client connection pool."""
        rows: list[AssetStatusRow] = []
        with self._client() as client:
            for asset in assets:
                if asset.is_partitioned is True:
                    categories = classify_asset_partitions(client, asset.path)
                    rows.extend(rows_for_categories(categories))
                else:
                    rows.extend(rows_for_unpartitioned_asset(asset))
        return rows

    @staticmethod
    def _client() -> DagsterGraphQLClient:
        return DagsterGraphQLClient(url=graphql_url(), headers=client_headers())

    @staticmethod
    def _iter_asset_record_paths(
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


def rows_for_unpartitioned_asset(asset: AssetOption) -> list[AssetStatusRow]:
    """Represent an unpartitioned asset as one row with an empty partition."""
    timestamp = asset.latest_materialization_timestamp
    # A record-only asset necessarily has historical state even if its definition
    # (and therefore its precise partitioning metadata) no longer exists.
    materialized = timestamp is not None or asset.is_partitioned is None
    return [
        {
            "row_id": f"{asset.label}\0",
            "asset": asset.label,
            "partition": "",
            "update_timestamp": _format_dagster_timestamp(timestamp)
            if timestamp
            else "",
            "status": "materialized" if materialized else "never-run",
            "skip_reason": "",
            "missing_files": "",
        }
    ]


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
                    "row_id": f"{asset}\0{partition}",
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
