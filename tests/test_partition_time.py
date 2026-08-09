from datetime import UTC, datetime
from unittest import TestCase

from query_app.frontend.partition_time import (
    StalePartitionFiltering,
    include_partition,
    is_stale_partition,
    partition_overlaps_window,
    partition_timestamp_range,
)


class PartitionTimestampRangeTests(TestCase):
    WINDOW_START = datetime(2026, 5, 17, tzinfo=UTC)
    WINDOW_END = datetime(2026, 5, 19, tzinfo=UTC)

    def test_parses_timestamp_range_suffix(self) -> None:
        result = partition_timestamp_range(
            "repoint251_2026-05-17T10:03:12_to_2026-05-18T10:03:11"
        )
        self.assertEqual(
            result,
            (
                datetime(2026, 5, 17, 10, 3, 12, tzinfo=UTC),
                datetime(2026, 5, 18, 10, 3, 11, tzinfo=UTC),
            ),
        )

    def test_supports_timezone_offsets(self) -> None:
        result = partition_timestamp_range(
            "desc_2026-05-17T10:00:00+02:00_to_2026-05-17T11:00:00+02:00"
        )
        self.assertEqual(result[0], datetime(2026, 5, 17, 8, tzinfo=UTC))

    def test_stale_range_has_no_overlap(self) -> None:
        self.assertTrue(
            is_stale_partition(
                "old_2026-05-10T00:00:00_to_2026-05-11T00:00:00",
                window_start=self.WINDOW_START,
                window_end=self.WINDOW_END,
            )
        )

    def test_overlapping_and_touching_ranges_are_not_stale(self) -> None:
        for partition in (
            "overlap_2026-05-16T00:00:00_to_2026-05-18T00:00:00",
            "touch_2026-05-16T00:00:00_to_2026-05-17T00:00:00",
        ):
            self.assertFalse(
                is_stale_partition(
                    partition,
                    window_start=self.WINDOW_START,
                    window_end=self.WINDOW_END,
                )
            )

    def test_unrecognized_partition_is_not_stale(self) -> None:
        self.assertFalse(
            is_stale_partition(
                "ordinary_partition",
                window_start=self.WINDOW_START,
                window_end=self.WINDOW_END,
            )
        )

    def test_partition_overlap_requires_a_recognized_overlapping_range(self) -> None:
        self.assertTrue(
            partition_overlaps_window(
                "current_2026-05-18T00:00:00_to_2026-05-20T00:00:00",
                window_start=self.WINDOW_START,
                window_end=self.WINDOW_END,
            )
        )
        for partition in (
            "old_2026-05-10T00:00:00_to_2026-05-11T00:00:00",
            "ordinary_partition",
            "",
        ):
            self.assertFalse(
                partition_overlaps_window(
                    partition,
                    window_start=self.WINDOW_START,
                    window_end=self.WINDOW_END,
                )
            )

    def test_stale_filtering_modes(self) -> None:
        stale = "old_2026-05-10T00:00:00_to_2026-05-11T00:00:00"
        common = {
            "partition": stale,
            "window_start": self.WINDOW_START,
            "window_end": self.WINDOW_END,
        }
        self.assertTrue(
            include_partition(
                status="not-run",
                mode=StalePartitionFiltering.SHOW_ALL,
                **common,
            )
        )
        self.assertFalse(
            include_partition(
                status="not-run",
                mode=StalePartitionFiltering.ACTIVE_ONLY,
                **common,
            )
        )
        self.assertTrue(
            include_partition(
                status="failed",
                mode=StalePartitionFiltering.ACTIVE_ONLY,
                **common,
            )
        )
        self.assertFalse(
            include_partition(
                status="failed",
                mode=StalePartitionFiltering.HIDE_ALL,
                **common,
            )
        )

    def test_active_only_excludes_non_stale_not_run_partitions(self) -> None:
        current = "current_2026-05-18T00:00:00_to_2026-05-20T00:00:00"
        common = {
            "partition": current,
            "mode": StalePartitionFiltering.ACTIVE_ONLY,
            "window_start": self.WINDOW_START,
            "window_end": self.WINDOW_END,
        }
        self.assertFalse(include_partition(status="not-run", **common))
        self.assertTrue(include_partition(status="materialized", **common))
