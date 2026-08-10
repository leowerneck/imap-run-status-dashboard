from datetime import UTC, datetime
from unittest import TestCase

from query_app.frontend.data import (
    AssetOption,
    _overlapping_asset_partition_keys,
)


class PartitionKeyReductionTests(TestCase):
    def test_parses_unique_names_and_preserves_actual_asset_ownership(self) -> None:
        in_range = "repoint_2026-05-17T00:00:00_to_2026-05-18T00:00:00"
        out_of_range = "repoint_2026-05-10T00:00:00_to_2026-05-11T00:00:00"
        only_on_second = "other_2026-05-17T12:00:00_to_2026-05-19T00:00:00"
        assets = (
            AssetOption("first", ("first",), True, (in_range, out_of_range)),
            AssetOption("second", ("second",), True, (in_range, only_on_second)),
        )

        keys, unique_count, matching_count = _overlapping_asset_partition_keys(
            assets,
            window_start=datetime(2026, 5, 17, tzinfo=UTC),
            window_end=datetime(2026, 5, 18, tzinfo=UTC),
        )

        self.assertEqual(unique_count, 3)
        self.assertEqual(matching_count, 2)
        self.assertEqual(
            keys,
            {
                (("first",), in_range),
                (("second",), in_range),
                (("second",), only_on_second),
            },
        )
