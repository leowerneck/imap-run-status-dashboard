from unittest import TestCase

from pydantic import ValidationError
from sqlalchemy import inspect
from sqlmodel import Session, SQLModel, create_engine, select

from query_app.models import (
    AppSettings,
    AppSettingsState,
    AttemptMetadata,
    ColumnFilterSettings,
)
from query_app.metadata_store import AttemptMetadataStore
from query_app.settings_store import AppSettingsStore


class AttemptMetadataTests(TestCase):
    def test_tags_reject_whitespace_and_semicolons(self) -> None:
        for tag in ("needs review", "needs\treview", "review;later"):
            with self.subTest(tag=tag), self.assertRaises(ValidationError):
                AttemptMetadata.model_validate(
                    {"dg_atttempt_id": "attempt-1", "tags": [tag]}
                )

    def test_tags_allow_unambiguous_names(self) -> None:
        metadata = AttemptMetadata.model_validate(
            {
                "dg_atttempt_id": "attempt-1",
                "tags": ["needs-review", "reviewed_ok"],
            }
        )
        self.assertEqual(metadata.tags, ["needs-review", "reviewed_ok"])

    def test_tags_convert_to_and_from_semicolon_separated_text(self) -> None:
        metadata = AttemptMetadata(
            dg_atttempt_id="attempt-1",
            tags=["needs-review", "reviewed_ok"],
        )
        self.assertEqual(metadata.tags_str, "needs-review; reviewed_ok")
        self.assertEqual(
            AttemptMetadata.parse_tags_str("needs-review; reviewed_ok; "),
            ["needs-review", "reviewed_ok"],
        )

    def test_json_tags_round_trip_and_attempt_id_is_indexed(self) -> None:
        test_engine = create_engine("sqlite://")
        SQLModel.metadata.create_all(test_engine)

        with Session(test_engine) as session:
            metadata = AttemptMetadata(
                dg_atttempt_id="attempt-1",
                tags=["reviewed", "important"],
                notes="Check the missing source files.",
            )
            session.add(metadata)
            session.commit()
            session.refresh(metadata)
            self.assertIsNotNone(metadata.id)

        with Session(test_engine) as session:
            stored = session.exec(select(AttemptMetadata)).one()
            self.assertEqual(stored.tags, ["reviewed", "important"])
            self.assertEqual(stored.notes, "Check the missing source files.")

        indexes = inspect(test_engine).get_indexes(AttemptMetadata.__tablename__)
        self.assertIn(
            ["dg_atttempt_id"],
            [index["column_names"] for index in indexes],
        )

    def test_store_upserts_fields_without_overwriting_other_metadata(self) -> None:
        test_engine = create_engine("sqlite://")
        SQLModel.metadata.create_all(test_engine)
        store = AttemptMetadataStore(test_engine)

        store.set_tags("attempt-1", ["reviewed", "important"])
        store.set_notes("attempt-1", "Check source files.")

        stored = store.get_many(["attempt-1"])["attempt-1"]
        self.assertEqual(stored.tags, ["reviewed", "important"])
        self.assertEqual(stored.notes, "Check source files.")
        with Session(test_engine) as session:
            self.assertEqual(len(session.exec(select(AttemptMetadata)).all()), 1)

    def test_store_validates_tags_before_writing(self) -> None:
        test_engine = create_engine("sqlite://")
        SQLModel.metadata.create_all(test_engine)
        store = AttemptMetadataStore(test_engine)

        with self.assertRaises(ValidationError):
            store.set_tags("attempt-1", ["needs review"])
        self.assertEqual(store.get_many(["attempt-1"]), {})


class AppSettingsStoreTests(TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://")
        SQLModel.metadata.create_all(self.engine)
        self.store = AppSettingsStore(self.engine)

    def tearDown(self) -> None:
        self.engine.dispose()

    def test_missing_profile_loads_defaults(self) -> None:
        settings = self.store.load()
        self.assertEqual(settings.start_mode, "days_3")
        self.assertEqual(settings.end_mode, "now")
        self.assertNotIn("not-run", settings.visible_statuses)

    def test_settings_round_trip_as_one_profile(self) -> None:
        settings = AppSettingsState(
            column_filters={
                "asset": ColumnFilterSettings(mode="pattern", value="^lo_l1b"),
                "status": ColumnFilterSettings(
                    mode="one_of", value=["failed", "skipped"]
                ),
            },
            sort_column="partition",
            sort_descending=True,
            start_mode="custom_days",
            custom_days_before=4.5,
            timestamp_filtering="partition_only",
            show_unpartitioned_assets=True,
            view_mode="summary",
            summary_column_filters={
                "instrument": ColumnFilterSettings(mode="pattern", value="^mag$")
            },
            summary_sort_column="failed",
            summary_sort_descending=True,
            summary_group_dimensions=["instrument", "data_level"],
        )
        self.store.save(settings)
        self.store.save(settings.model_copy(update={"end_mode": "custom"}))

        loaded = self.store.load()
        self.assertEqual(loaded, settings.model_copy(update={"end_mode": "custom"}))
        with Session(self.engine) as session:
            self.assertEqual(len(session.exec(select(AppSettings)).all()), 1)

    def test_invalid_saved_document_falls_back_to_defaults(self) -> None:
        with Session(self.engine) as session:
            session.add(
                AppSettings(
                    profile="default",
                    settings={"timestamp_filtering": "unknown"},
                )
            )
            session.commit()

        self.assertEqual(self.store.load().timestamp_filtering, "active_only")
