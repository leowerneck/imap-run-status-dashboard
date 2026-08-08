"""Example usage of the generated synchronous Dagster GraphQL client."""

import os
from collections.abc import Iterator, Sequence
from time import time

from dagster_graphql_client import (
    AssetKeyInput,
    AssetRecordsAssetRecordsOrErrorAssetRecordConnection,
    AssetStatusAssetNodes,
    DagsterGraphQLClient,
    RecentFailedRunsRunsOrErrorRuns,
)


PAGE_SIZE = 1_000


def graphql_url() -> str:
    """Return DAGSTER_GRAPHQL_URL, or derive it from DAGSTER_BASE_URL."""
    if url := os.getenv("DAGSTER_GRAPHQL_URL"):
        return url
    return f"{os.environ['DAGSTER_BASE_URL'].rstrip('/')}/graphql"


def dagster_ui_url() -> str:
    """Return the Dagster UI base URL associated with the GraphQL endpoint."""
    if url := os.getenv("DAGSTER_BASE_URL"):
        return url.rstrip("/")
    return graphql_url().removesuffix("/graphql").rstrip("/")


def client_headers() -> dict[str, str] | None:
    """Build the authentication header used by Dagster Cloud, when configured."""
    if token := os.getenv("DAGSTER_API_TOKEN"):
        return {"Dagster-Cloud-Api-Token": token}
    return None


def iter_asset_key_paths(
    client: DagsterGraphQLClient,
) -> Iterator[list[str]]:
    """Page through every asset record and yield its key path."""
    cursor: str | None = None

    while True:
        result = client.asset_records(cursor=cursor, limit=PAGE_SIZE)
        connection = result.asset_records_or_error
        if not isinstance(
            connection, AssetRecordsAssetRecordsOrErrorAssetRecordConnection
        ):
            raise RuntimeError(connection.message)

        for asset in connection.assets:
            yield asset.key.path

        next_cursor = connection.cursor
        if not next_cursor or next_cursor == cursor:
            return
        cursor = next_cursor


def get_asset_statuses(
    client: DagsterGraphQLClient,
    asset_key_paths: Sequence[list[str]],
) -> list[AssetStatusAssetNodes]:
    """Fetch materialization and partition status for the supplied assets."""
    result = client.asset_status(
        asset_keys=[AssetKeyInput(path=path) for path in asset_key_paths]
    )
    return result.asset_nodes


def main() -> None:
    # The context manager closes the generated client's synchronous httpx client.
    with DagsterGraphQLClient(
        url=graphql_url(),
        headers=client_headers(),
    ) as client:
        asset_key_paths = list(iter_asset_key_paths(client))
        statuses = get_asset_statuses(client, asset_key_paths)

        # Query runs that entered their current failed state in the last 24 hours.
        failed_result = client.recent_failed_runs(
            since=time() - 24 * 60 * 60,
            limit=100,
        ).runs_or_error
        if not isinstance(failed_result, RecentFailedRunsRunsOrErrorRuns):
            raise RuntimeError(failed_result.message)

    print(f"Found {len(asset_key_paths)} asset records")
    for status in statuses:
        latest = (
            status.asset_materializations[0] if status.asset_materializations else None
        )
        print(
            status.asset_key.path,
            "latest_timestamp=",
            latest.timestamp if latest else None,
            "latest_run_id=",
            latest.run_id if latest else None,
            "partition_stats=",
            status.partition_stats,
        )

    print(f"Found {len(failed_result.results)} recent failed runs")
    for run in failed_result.results:
        print(run.run_id, run.job_name, run.update_time)


if __name__ == "__main__":
    main()
