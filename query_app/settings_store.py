"""Persistence for validated dashboard settings profiles."""

from datetime import UTC, datetime
import logging

from pydantic import ValidationError
from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from query_app.db import engine
from query_app.models import AppSettings, AppSettingsState


logger = logging.getLogger("uvicorn.error.query_app.settings")


class AppSettingsStore:
    """Load and replace a named application-settings document."""

    def __init__(self, db_engine: Engine = engine, profile: str = "default") -> None:
        self.engine = db_engine
        self.profile = profile

    def load(self) -> AppSettingsState:
        with Session(self.engine) as session:
            record = session.exec(
                select(AppSettings).where(AppSettings.profile == self.profile)
            ).first()
            if record is None:
                return AppSettingsState()
            try:
                return AppSettingsState.model_validate(record.settings)
            except ValidationError as exc:
                logger.warning(
                    "Saved application settings for profile %r are invalid; "
                    "using defaults. Validation error: %s. Saved document: %r",
                    self.profile,
                    exc,
                    record.settings,
                )
                return AppSettingsState()

    def save(self, settings: AppSettingsState) -> None:
        document = settings.model_dump(mode="json")
        with Session(self.engine) as session:
            record = session.exec(
                select(AppSettings).where(AppSettings.profile == self.profile)
            ).first()
            if record is None:
                record = AppSettings(profile=self.profile)
                session.add(record)
            record.settings = document
            record.schema_version = 1
            record.updated_at = datetime.now(UTC)
            session.commit()
