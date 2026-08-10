"""Typed data access and view models for the asset-status UI."""

from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
import logging
from time import perf_counter
from typing import TypedDict
from urllib.parse import quote, urlencode

from dagster_graphql_client import DagsterGraphQLClient
from dagster_graphql_client.enums import (
    AssetMaterializationFailureType,
    RunStatus,
)
from dagster_graphql_client.failed_partition_runs import (
    FailedPartitionRunsRunsOrErrorRuns as FailedPartitionRuns,
)
from dagster_graphql_client.recent_asset_activity import (
    RecentAssetActivityRunsOrErrorRuns as RecentRuns,
)
from dagster_graphql_client.run_asset_activity import (
    RunAssetActivityRunOrErrorRun as ActivityRun,
    RunAssetActivityRunOrErrorRunEventConnectionEventsAssetMaterializationPlannedEvent as PlannedEvent,
    RunAssetActivityRunOrErrorRunEventConnectionEventsRunFailureEvent as RunFailureEvent,
)
from demo_api import client_headers, dagster_ui_url, graphql_url
from partition_classifier import (
    PartitionCategory,
    get_native_partition_categories_batch,
    get_partition_failure_details,
)

from query_app.event_identity import make_attempt_id, make_event_id, make_run_event_id

from .partition_time import partition_overlaps_window


logger = logging.getLogger("uvicorn.error.query_app.data")

RUN_PAGE_SIZE = 100
EVENT_PAGE_SIZE = 1_000
RESOLUTION_EVENT_PAGE_SIZE = 100
ACTIVE_RUN_STATUSES = {
    RunStatus.QUEUED,
    RunStatus.NOT_STARTED,
    RunStatus.MANAGED,
    RunStatus.STARTING,
    RunStatus.STARTED,
    RunStatus.CANCELING,
}


class AssetStatusRow(TypedDict):
    row_id: str
    asset: str
    partition: str
    update_timestamp: str
    status: str
    skip_reason: str
    missing_files: str
    asset_url: str
    partition_url: str
    status_url: str
    updated_in_window: bool
    attempt_id: str | None
    event_id: str | None
    run_id: str | None
    event_type: str | None
    event_scope: str | None
    step_key: str | None
    tags: str
    notes: str


@dataclass(frozen=True, slots=True)
class AssetOption:
    label: str
    path: tuple[str, ...]
    is_partitioned: bool | None
    partition_keys: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class _ActivityRow:
    asset_path: tuple[str, ...]
    partition: str
    timestamp: str
    sort_timestamp: float
    status: str
    attempt_id: str | None = None
    event_id: str | None = None
    run_id: str | None = None
    event_type: str | None = None
    event_scope: str | None = None
    step_key: str | None = None
    updated_in_window: bool = True
    skip_reason: str = ""
    missing_files: str = ""


class DagsterAssetsDataSource:
    """Load asset information through the generated synchronous client."""

    def list_assets(self) -> list[AssetOption]:
        started = perf_counter()
        with self._client() as client:
            assets = {
                tuple(node.asset_key.path): AssetOption(
                    label=" / ".join(node.asset_key.path),
                    path=tuple(node.asset_key.path),
                    is_partitioned=node.is_partitioned,
                    partition_keys=tuple(node.partition_keys),
                )
                for node in client.all_asset_definitions().asset_nodes
            }
        result = sorted(
            assets.values(),
            key=lambda asset: asset.label.casefold(),
        )
        logger.info(
            "Dagster timing: asset definitions %.3fs (%d assets)",
            perf_counter() - started,
            len(result),
        )
        return result

    def load_recent_status_rows(
        self,
        *,
        start: datetime,
        end: datetime,
        include_partition_ranges: bool,
        assets: tuple[AssetOption, ...],
    ) -> list[AssetStatusRow]:
        """Load recent partition activity without expanding every asset."""
        total_started = perf_counter()
        since = start.timestamp()
        until = end.timestamp()
        dagster_source = graphql_url()
        asset_paths = frozenset(asset.path for asset in assets)
        latest: dict[tuple[tuple[str, ...], str], _ActivityRow] = {}
        run_pages = 0
        runs = 0
        event_pages = 0
        partition_filter_started = perf_counter()
        overlapping_keys, unique_partition_count, matching_partition_count = (
            _overlapping_asset_partition_keys(
                assets,
                window_start=start,
                window_end=end,
            )
            if include_partition_ranges
            else (set(), 0, 0)
        )
        logger.info(
            "Dagster timing: partition-name filtering %.3fs "
            "(%d unique names, %d matching names, %d asset/partition pairs)",
            perf_counter() - partition_filter_started,
            unique_partition_count,
            matching_partition_count,
            len(overlapping_keys),
        )
        activity_started = perf_counter()
        with self._client() as client:
            cursor: str | None = None
            while True:
                result = client.recent_asset_activity(
                    since=since,
                    until=until,
                    cursor=cursor,
                    limit=RUN_PAGE_SIZE,
                    event_limit=EVENT_PAGE_SIZE,
                ).runs_or_error
                if not isinstance(result, RecentRuns):
                    raise RuntimeError(result.message)
                if not result.results:
                    break
                run_pages += 1
                runs += len(result.results)

                for run_record in result.results:
                    partition = next(
                        (
                            tag.value
                            for tag in run_record.tags
                            if tag.key == "dagster/partition"
                        ),
                        "",
                    )
                    events = list(run_record.event_connection.events)
                    event_cursor = run_record.event_connection.cursor
                    has_more = run_record.event_connection.has_more
                    while has_more:
                        event_pages += 1
                        continuation = client.run_asset_activity(
                            run_id=run_record.run_id,
                            cursor=event_cursor,
                            limit=EVENT_PAGE_SIZE,
                        ).run_or_error
                        if not isinstance(continuation, ActivityRun):
                            raise RuntimeError(continuation.message)
                        connection = continuation.event_connection
                        events.extend(connection.events)
                        if connection.cursor == event_cursor:
                            break
                        event_cursor = connection.cursor
                        has_more = connection.has_more

                    terminal_keys: set[tuple[tuple[str, ...], str]] = set()
                    for event in events:
                        activity = _activity_from_event(
                            event,
                            partition,
                            window_start=since,
                            window_end=until,
                            dagster_source=dagster_source,
                        )
                        if activity is not None:
                            terminal_keys.add((activity.asset_path, activity.partition))
                            _keep_latest(latest, activity, asset_paths)

                    if (
                        run_record.status in ACTIVE_RUN_STATUSES
                        or run_record.status is RunStatus.FAILURE
                    ):
                        planned_paths = {
                            tuple(event.asset_key.path)
                            for event in events
                            if event.typename__ == "AssetMaterializationPlannedEvent"
                            and event.asset_key is not None
                        }
                        selected_paths = {
                            tuple(selection.path)
                            for selection in run_record.asset_selection or []
                        }
                        for path in planned_paths | selected_paths:
                            if (path, partition) in terminal_keys:
                                continue
                            updated = run_record.update_time or since
                            inferred_status = (
                                "failed"
                                if run_record.status is RunStatus.FAILURE
                                else "materializing"
                            )
                            _keep_latest(
                                latest,
                                _ActivityRow(
                                    asset_path=path,
                                    partition=partition,
                                    timestamp=_format_unix_seconds(updated),
                                    sort_timestamp=updated,
                                    status=inferred_status,
                                    attempt_id=make_attempt_id(
                                        dagster_source=dagster_source,
                                        run_id=run_record.run_id,
                                        asset_path=path,
                                        partition=partition,
                                    ),
                                    run_id=run_record.run_id,
                                    updated_in_window=since <= updated <= until,
                                ),
                                asset_paths,
                            )

                next_cursor = result.results[-1].run_id
                if len(result.results) < RUN_PAGE_SIZE or next_cursor == cursor:
                    break
                cursor = next_cursor

            not_run_count = 0
            for asset_path, partition in overlapping_keys:
                if (asset_path, partition) not in latest:
                    not_run_count += 1
                    latest[(asset_path, partition)] = _ActivityRow(
                        asset_path=asset_path,
                        partition=partition,
                        timestamp="",
                        sort_timestamp=float("-inf"),
                        status="not-run",
                        updated_in_window=False,
                    )

            activity_elapsed = perf_counter() - activity_started
            reconcile_started = perf_counter()
            if end >= datetime.now(UTC) - timedelta(minutes=5):
                _reconcile_native_statuses(client, latest)
            elif overlapping_keys:
                _reconcile_native_statuses(client, latest, keys=overlapping_keys)
            if overlapping_keys:
                _reconcile_partition_events(
                    client,
                    latest,
                    overlapping_keys,
                    dagster_source=dagster_source,
                )
                _reconcile_run_failures(
                    client,
                    latest,
                    overlapping_keys,
                    dagster_source=dagster_source,
                )
            reconcile_elapsed = perf_counter() - reconcile_started

        logger.info(
            "Dagster timing: recent activity %.3fs "
            "(%d run pages, %d runs, %d continuation event pages, %d active rows)",
            activity_elapsed,
            run_pages,
            runs,
            event_pages,
            len(latest),
        )
        logger.info(
            "Dagster timing: native status reconciliation %.3fs (%d assets)",
            reconcile_elapsed,
            len({asset_path for asset_path, _partition in latest}),
        )

        serialization_started = perf_counter()
        ui_url = dagster_ui_url()
        result = [_row_from_activity(row, ui_url) for row in latest.values()]
        serialization_elapsed = perf_counter() - serialization_started
        logger.info(
            "Dagster timing: in-range not-run synthesis (%d rows added)",
            not_run_count,
        )
        logger.info(
            "Dagster timing: row serialization %.3fs; total data load %.3fs "
            "(%d rows)",
            serialization_elapsed,
            perf_counter() - total_started,
            len(result),
        )
        return result

    @staticmethod
    def _client() -> DagsterGraphQLClient:
        return DagsterGraphQLClient(url=graphql_url(), headers=client_headers())


def _overlapping_asset_partition_keys(
    assets: tuple[AssetOption, ...],
    *,
    window_start: datetime,
    window_end: datetime,
) -> tuple[set[tuple[tuple[str, ...], str]], int, int]:
    """Parse each unique partition name once, retaining its actual asset owners."""
    owners: dict[str, list[tuple[str, ...]]] = {}
    for asset in assets:
        for partition in asset.partition_keys:
            owners.setdefault(partition, []).append(asset.path)

    matching_names = {
        partition
        for partition in owners
        if partition_overlaps_window(
            partition,
            window_start=window_start,
            window_end=window_end,
        )
    }
    keys = {
        (asset_path, partition)
        for partition in matching_names
        for asset_path in owners[partition]
    }
    return keys, len(owners), len(matching_names)


def _format_dagster_timestamp(value: str) -> str:
    """Format Dagster's millisecond event timestamp as UTC ISO-8601."""
    try:
        numeric = float(value)
    except ValueError:
        return value
    return datetime.fromtimestamp(numeric / 1_000, tz=UTC).isoformat(timespec="seconds")


def _format_unix_seconds(value: float) -> str:
    return datetime.fromtimestamp(value, tz=UTC).isoformat(timespec="seconds")


def _activity_from_event(
    event: object,
    run_partition: str,
    *,
    window_start: float,
    window_end: float,
    dagster_source: str,
) -> _ActivityRow | None:
    typename = getattr(event, "typename__", "")
    if typename not in {
        "MaterializationEvent",
        "FailedToMaterializeEvent",
        "ObservationEvent",
    }:
        return None
    asset_key = getattr(event, "asset_key", None)
    if asset_key is None:
        return None

    timestamp = event.timestamp
    partition = event.partition or run_partition
    status = "materialized"
    reason = ""
    missing_files = ""
    attempt_id = make_attempt_id(
        dagster_source=dagster_source,
        run_id=event.run_id,
        asset_path=asset_key.path,
        partition=partition,
    )

    if typename == "FailedToMaterializeEvent":
        status = (
            "skipped"
            if event.materialization_failure_type
            is AssetMaterializationFailureType.SKIPPED
            else "failed"
        )
        reason = (
            event.materialization_failure_reason.value if status == "skipped" else ""
        )
        metadata = _text_metadata(event.metadata_entries)
        missing_files = metadata.get("missing_files", "") if status == "skipped" else ""
    elif typename == "ObservationEvent":
        metadata = _text_metadata(event.metadata_entries)
        observation_status = metadata.get("status", "")
        if not observation_status.casefold().startswith("skipped"):
            return None
        status = "skipped"
        reason = observation_status
        missing_files = metadata.get("missing_files", "")

    return _ActivityRow(
        asset_path=tuple(asset_key.path),
        partition=partition,
        timestamp=_format_dagster_timestamp(timestamp),
        sort_timestamp=float(timestamp) / 1_000,
        status=status,
        attempt_id=attempt_id,
        event_id=make_event_id(
            attempt_id=attempt_id,
            event_type=typename,
            timestamp=timestamp,
            step_key=event.step_key,
        ),
        run_id=event.run_id,
        event_type=typename,
        event_scope="asset",
        step_key=event.step_key,
        updated_in_window=window_start <= float(timestamp) / 1_000 <= window_end,
        skip_reason=reason,
        missing_files=missing_files,
    )


def _text_metadata(entries: list[object]) -> dict[str, str]:
    return {entry.label: entry.text for entry in entries if hasattr(entry, "text")}


def _keep_latest(
    rows: dict[tuple[tuple[str, ...], str], _ActivityRow],
    candidate: _ActivityRow,
    asset_paths: frozenset[tuple[str, ...]] | None,
) -> None:
    if asset_paths is not None and candidate.asset_path not in asset_paths:
        return
    key = (candidate.asset_path, candidate.partition)
    existing = rows.get(key)
    failed_beats_in_flight = (
        candidate.status == "failed"
        and existing is not None
        and existing.status == "materializing"
    )
    in_flight_does_not_beat_failed = (
        candidate.status == "materializing"
        and existing is not None
        and existing.status == "failed"
    )
    if (
        existing is None
        or failed_beats_in_flight
        or (
            not in_flight_does_not_beat_failed
            and candidate.sort_timestamp >= existing.sort_timestamp
        )
    ):
        rows[key] = candidate


def _row_from_activity(activity: _ActivityRow, ui_base_url: str) -> AssetStatusRow:
    asset = " / ".join(activity.asset_path)
    asset_route = "/".join(quote(segment, safe="") for segment in activity.asset_path)
    asset_url = f"{ui_base_url}/assets/{asset_route}"
    partition_query = {"view": "partitions"}
    if activity.partition:
        partition_query["partition"] = activity.partition
    partition_url = f"{asset_url}?{urlencode(partition_query)}"
    status_query = dict(partition_query)
    if activity.partition:
        status_query["showAllEvents"] = "true"
    return {
        "row_id": f"{asset}\0{activity.partition}",
        "asset": asset,
        "partition": activity.partition,
        "update_timestamp": activity.timestamp,
        "status": activity.status,
        "skip_reason": activity.skip_reason,
        "missing_files": activity.missing_files,
        "asset_url": f"{asset_url}?view=overview",
        "partition_url": partition_url,
        "status_url": f"{asset_url}?{urlencode(status_query)}",
        "updated_in_window": activity.updated_in_window,
        "attempt_id": activity.attempt_id,
        "event_id": activity.event_id,
        "run_id": activity.run_id,
        "event_type": activity.event_type,
        "event_scope": activity.event_scope,
        "step_key": activity.step_key,
        "tags": "",
        "notes": "",
    }


def _reconcile_native_statuses(
    client: DagsterGraphQLClient,
    rows: dict[tuple[tuple[str, ...], str], _ActivityRow],
    *,
    keys: set[tuple[tuple[str, ...], str]] | None = None,
) -> None:
    """Replace event heuristics with Dagster's current native status where known."""
    target_keys = set(rows) if keys is None else keys
    native_by_asset = get_native_partition_categories_batch(
        client,
        {asset_path for asset_path, _partition in target_keys},
    )
    for asset_path, native in native_by_asset.items():
        status_by_partition = {
            partition: category.value
            for category in (
                PartitionCategory.MATERIALIZED,
                PartitionCategory.MATERIALIZING,
                PartitionCategory.FAILED,
            )
            for partition in native[category]
        }
        for key, row in tuple(rows.items()):
            if key not in target_keys or row.asset_path != asset_path:
                continue
            native_status = status_by_partition.get(row.partition)
            if native_status is None or native_status == row.status:
                continue
            rows[key] = _ActivityRow(
                asset_path=row.asset_path,
                partition=row.partition,
                timestamp=row.timestamp,
                sort_timestamp=row.sort_timestamp,
                status=native_status,
                attempt_id=row.attempt_id,
                event_id=row.event_id,
                run_id=row.run_id,
                event_type=row.event_type,
                event_scope=row.event_scope,
                step_key=row.step_key,
                updated_in_window=row.updated_in_window,
                skip_reason="",
                missing_files="",
            )


def _reconcile_partition_events(
    client: DagsterGraphQLClient,
    rows: dict[tuple[tuple[str, ...], str], _ActivityRow],
    keys: set[tuple[tuple[str, ...], str]],
    *,
    dagster_source: str,
) -> None:
    """Resolve backing failure/skip events for overlapping partition statuses."""
    for asset_path in {asset_path for asset_path, _partition in keys}:
        candidates = [
            partition
            for (row_asset_path, partition), row in rows.items()
            if (row_asset_path, partition) in keys
            and row_asset_path == asset_path
            and row.status
            in {PartitionCategory.NOT_RUN.value, PartitionCategory.FAILED.value}
        ]
        for partition, detail in get_partition_failure_details(
            client, asset_path, candidates
        ).items():
            key = (asset_path, partition)
            existing = rows[key]
            if existing.status == PartitionCategory.NOT_RUN.value and not detail.skipped:
                continue
            if existing.status == PartitionCategory.FAILED.value and detail.skipped:
                continue
            metadata = dict(detail.metadata)
            attempt_id = make_attempt_id(
                dagster_source=dagster_source,
                run_id=detail.run_id,
                asset_path=asset_path,
                partition=partition,
            )
            rows[key] = _ActivityRow(
                asset_path=asset_path,
                partition=partition,
                timestamp=_format_dagster_timestamp(detail.timestamp),
                sort_timestamp=_dagster_timestamp_sort_key(detail.timestamp),
                status=(
                    PartitionCategory.SKIPPED.value
                    if detail.skipped
                    else PartitionCategory.FAILED.value
                ),
                attempt_id=attempt_id,
                event_id=make_event_id(
                    attempt_id=attempt_id,
                    event_type=detail.event_type,
                    timestamp=detail.timestamp,
                    step_key=detail.step_key,
                ),
                run_id=detail.run_id,
                event_type=detail.event_type,
                event_scope="asset",
                step_key=detail.step_key,
                updated_in_window=existing.updated_in_window,
                skip_reason=detail.reason if detail.skipped else "",
                missing_files=(
                    metadata.get("missing_files", "") if detail.skipped else ""
                ),
            )


def _reconcile_run_failures(
    client: DagsterGraphQLClient,
    rows: dict[tuple[tuple[str, ...], str], _ActivityRow],
    keys: set[tuple[tuple[str, ...], str]],
    *,
    dagster_source: str,
) -> None:
    """Resolve aggregate failures through planned attempts and run failures."""
    failure_cache: dict[str, RunFailureEvent | None] = {}
    partition_run_cache: dict[str, dict[tuple[str, ...], str]] = {}
    for asset_path in {asset_path for asset_path, _partition in keys}:
        candidates = [
            partition
            for (row_asset_path, partition), row in rows.items()
            if (row_asset_path, partition) in keys
            and row_asset_path == asset_path
            and row.status == PartitionCategory.FAILED.value
            and row.event_id is None
        ]
        resolved: dict[str, str] = {}
        for partition in candidates:
            run_id = rows[(asset_path, partition)].run_id
            if run_id is None:
                if partition not in partition_run_cache:
                    target_paths = {
                        candidate_asset_path
                        for (candidate_asset_path, candidate_partition), candidate_row
                        in rows.items()
                        if (candidate_asset_path, candidate_partition) in keys
                        and candidate_partition == partition
                        and candidate_row.status == PartitionCategory.FAILED.value
                        and candidate_row.event_id is None
                        and candidate_row.run_id is None
                    }
                    partition_run_cache[partition] = _failed_run_ids_by_asset(
                        client,
                        partition,
                        target_paths,
                        failure_cache,
                    )
                run_id = partition_run_cache[partition].get(asset_path)
            if run_id is not None:
                resolved[partition] = run_id
        for partition in set(candidates) - resolved.keys():
            key = (asset_path, partition)
            rows[key] = replace(
                rows[key],
                status=PartitionCategory.NOT_FOUND.value,
            )
        for partition, resolved_run_id in resolved.items():
            failure = failure_cache.get(resolved_run_id)
            if resolved_run_id not in failure_cache:
                failure = _latest_run_failure_event(client, resolved_run_id)
                failure_cache[resolved_run_id] = failure
            attempt_id = make_attempt_id(
                dagster_source=dagster_source,
                run_id=resolved_run_id,
                asset_path=asset_path,
                partition=partition,
            )
            key = (asset_path, partition)
            existing = rows[key]
            if failure is None:
                rows[key] = _ActivityRow(
                    asset_path=existing.asset_path,
                    partition=existing.partition,
                    timestamp=existing.timestamp,
                    sort_timestamp=existing.sort_timestamp,
                    status=existing.status,
                    attempt_id=attempt_id,
                    run_id=resolved_run_id,
                    updated_in_window=existing.updated_in_window,
                )
                continue
            rows[key] = _ActivityRow(
                asset_path=existing.asset_path,
                partition=existing.partition,
                timestamp=_format_dagster_timestamp(failure.timestamp),
                sort_timestamp=_dagster_timestamp_sort_key(failure.timestamp),
                status=existing.status,
                attempt_id=attempt_id,
                event_id=make_run_event_id(
                    dagster_source=dagster_source,
                    run_id=failure.run_id,
                    event_type=failure.typename__,
                    timestamp=failure.timestamp,
                    step_key=failure.step_key,
                ),
                run_id=failure.run_id,
                event_type=failure.typename__,
                event_scope="run",
                step_key=failure.step_key,
                updated_in_window=existing.updated_in_window,
            )


def _failed_run_ids_by_asset(
    client: DagsterGraphQLClient,
    partition: str,
    target_paths: set[tuple[str, ...]],
    failure_cache: dict[str, RunFailureEvent | None],
) -> dict[tuple[str, ...], str]:
    """Find the latest failed run selecting each asset for one partition."""
    latest: dict[tuple[str, ...], tuple[float, str]] = {}
    cursor: str | None = None
    while True:
        result = client.failed_partition_runs(
            partition=partition,
            cursor=cursor,
            limit=RUN_PAGE_SIZE,
        ).runs_or_error
        if not isinstance(result, FailedPartitionRuns):
            raise RuntimeError(result.message)
        for run_record in result.results:
            selected_paths = {
                tuple(selection.path)
                for selection in run_record.asset_selection or []
            }
            unresolved_paths = target_paths - latest.keys()
            if not unresolved_paths <= selected_paths:
                planned_paths, failure = _run_resolution_details(
                    client, run_record.run_id
                )
                failure_cache[run_record.run_id] = failure
            else:
                planned_paths = set()
            update_time = run_record.update_time or float("-inf")
            for path in (selected_paths | planned_paths) & target_paths:
                existing = latest.get(path)
                if existing is None or update_time > existing[0]:
                    latest[path] = (update_time, run_record.run_id)
            if target_paths <= latest.keys():
                return {
                    path: run_id for path, (_updated, run_id) in latest.items()
                }

        next_cursor = result.results[-1].run_id if result.results else None
        if (
            len(result.results) < RUN_PAGE_SIZE
            or not next_cursor
            or next_cursor == cursor
        ):
            break
        cursor = next_cursor
    return {path: run_id for path, (_update_time, run_id) in latest.items()}


def _run_resolution_details(
    client: DagsterGraphQLClient,
    run_id: str,
) -> tuple[set[tuple[str, ...]], RunFailureEvent | None]:
    paths: set[tuple[str, ...]] = set()
    latest_failure: RunFailureEvent | None = None
    cursor: str | None = None
    while True:
        result = client.run_asset_activity(
            run_id=run_id,
            cursor=cursor,
            limit=RESOLUTION_EVENT_PAGE_SIZE,
        ).run_or_error
        if not isinstance(result, ActivityRun):
            raise RuntimeError(result.message)
        connection = result.event_connection
        paths.update(
            tuple(event.asset_key.path)
            for event in connection.events
            if isinstance(event, PlannedEvent) and event.asset_key is not None
        )
        for event in connection.events:
            if isinstance(event, RunFailureEvent) and (
                latest_failure is None
                or _dagster_timestamp_sort_key(event.timestamp)
                > _dagster_timestamp_sort_key(latest_failure.timestamp)
            ):
                latest_failure = event
        next_cursor = connection.cursor
        if not connection.has_more or not next_cursor or next_cursor == cursor:
            return paths, latest_failure
        cursor = next_cursor


def _latest_run_failure_event(
    client: DagsterGraphQLClient, run_id: str
) -> RunFailureEvent | None:
    latest: RunFailureEvent | None = None
    cursor: str | None = None
    while True:
        result = client.run_asset_activity(
            run_id=run_id,
            cursor=cursor,
            limit=EVENT_PAGE_SIZE,
        ).run_or_error
        if not isinstance(result, ActivityRun):
            raise RuntimeError(result.message)
        connection = result.event_connection
        for event in connection.events:
            if isinstance(event, RunFailureEvent) and (
                latest is None
                or _dagster_timestamp_sort_key(event.timestamp)
                > _dagster_timestamp_sort_key(latest.timestamp)
            ):
                latest = event
        next_cursor = connection.cursor
        if not connection.has_more or not next_cursor or next_cursor == cursor:
            return latest
        cursor = next_cursor


def _dagster_timestamp_sort_key(value: str) -> float:
    try:
        return float(value) / 1_000
    except ValueError:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
