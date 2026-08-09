"""Application-aware timestamp ranges encoded in partition names."""

from datetime import UTC, datetime
from enum import StrEnum
import re


class StalePartitionFiltering(StrEnum):
    SHOW_ALL = "show_all"
    ACTIVE_ONLY = "active_only"
    HIDE_ALL = "hide_all"


class PartitionTimestampUsage(StrEnum):
    STALE_ONLY = "stale_only"
    TIMESTAMP_FILTERING = "timestamp_filtering"


_TIMESTAMP = (
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
    r"(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?"
)
_TIMESTAMP_RANGE_SUFFIX = re.compile(
    rf"_(?P<start>{_TIMESTAMP})_to_(?P<end>{_TIMESTAMP})$"
)


def partition_timestamp_range(partition: str) -> tuple[datetime, datetime] | None:
    """Parse a trailing ``_<timestamp>_to_<timestamp>`` partition range."""
    match = _TIMESTAMP_RANGE_SUFFIX.search(partition)
    if match is None:
        return None
    start = _parse_timestamp(match.group("start"))
    end = _parse_timestamp(match.group("end"))
    if start > end:
        return None
    return start, end


def is_stale_partition(
    partition: str,
    *,
    window_start: datetime,
    window_end: datetime,
) -> bool:
    """Return whether a recognized partition range does not overlap a window."""
    timestamp_range = partition_timestamp_range(partition)
    if timestamp_range is None:
        return False
    partition_start, partition_end = timestamp_range
    return partition_end < window_start or partition_start > window_end


def partition_overlaps_window(
    partition: str,
    *,
    window_start: datetime,
    window_end: datetime,
) -> bool:
    """Return whether a recognized partition range overlaps the window."""
    timestamp_range = partition_timestamp_range(partition)
    if timestamp_range is None:
        return False
    partition_start, partition_end = timestamp_range
    return partition_end >= window_start and partition_start <= window_end


def include_partition(
    partition: str,
    status: str,
    *,
    mode: StalePartitionFiltering,
    window_start: datetime,
    window_end: datetime,
) -> bool:
    """Apply the selected stale-partition policy to one status row."""
    stale = is_stale_partition(
        partition,
        window_start=window_start,
        window_end=window_end,
    )
    if mode is StalePartitionFiltering.SHOW_ALL:
        return True
    if mode is StalePartitionFiltering.ACTIVE_ONLY:
        return status != "not-run"
    if mode is StalePartitionFiltering.HIDE_ALL:
        return not stale
    return True


def _parse_timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return (
        parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)
    )
