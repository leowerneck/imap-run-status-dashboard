from unittest import TestCase

from pydantic import ValidationError
from sqlalchemy import inspect
from sqlmodel import Session, SQLModel, create_engine, select

from query_app.models import AttemptMetadata
from query_app.metadata_store import AttemptMetadataStore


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
