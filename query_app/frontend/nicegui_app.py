from nicegui import ui

from query_app.db import create_db_and_tables

from .elems import AssetsStatusView, UIElem


class AppView(UIElem):
    def render(self) -> None:
        self.assets_status_view = AssetsStatusView().build()


@ui.page("/")
def index() -> None:
    AppView().build()


if __name__ in {"__main__", "__mp_main__"}:
    create_db_and_tables()
    ui.run(
        title="Dagster asset status",
        favicon="📊",
        reload=False,
        uvicorn_logging_level="info",
    )
