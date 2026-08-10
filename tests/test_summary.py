from unittest import TestCase

from query_app.frontend.data import parse_asset_name
from query_app.frontend.summary import summarize_status_rows


class SummaryTests(TestCase):
    def test_asset_name_parser_preserves_descriptor_underscores(self) -> None:
        self.assertEqual(
            parse_asset_name("mag_l1d_gradiometry_offsets_norm"),
            ("mag", "l1d", "gradiometry_offsets_norm"),
        )

    def test_failed_parse_uses_whole_asset_as_descriptor(self) -> None:
        self.assertEqual(parse_asset_name("unstructured"), (None, None, "unstructured"))

    def test_disabled_dimension_is_aggregated(self) -> None:
        rows = [
            {"asset": "mag_l1d_first", "status": "failed", "missing_file": ""},
            {
                "asset": "mag_l1d_second",
                "status": "materialized",
                "missing_file": "",
            },
        ]
        result = summarize_status_rows(rows, {"instrument", "data_level"})  # type: ignore[arg-type]
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["failed"], 1)
        self.assertEqual(result[0]["materialized"], 1)
        self.assertEqual(result[0]["descriptor"], "")

    def test_missing_file_can_be_a_grouping_dimension(self) -> None:
        rows = [
            {"asset": "mag_l1d_first", "status": "skipped", "missing_file": "SPICE"},
            {"asset": "mag_l1d_second", "status": "skipped", "missing_file": "ultra_l1a"},
        ]
        result = summarize_status_rows(rows, {"missing_file"})  # type: ignore[arg-type]
        self.assertEqual(
            {row["missing_file"]: row["skipped"] for row in result},
            {"SPICE": 1, "ultra_l1a": 1},
        )
