"""Reusable NiceGUI elements for the Dagster query application."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Self

from nicegui import run, ui
from nicegui.elements.button import Button
from nicegui.elements.input import Input
from nicegui.elements.label import Label
from nicegui.elements.select import Select
from nicegui.elements.table import Table

from .data import AssetOption, AssetStatusRow, DagsterAssetsDataSource


class UIElem(ABC):
    @abstractmethod
    def render(self) -> None:
        """Create the UI element."""

    def build(self) -> Self:
        self.render()
        return self


class PageHeader(UIElem):
    def render(self) -> None:
        with ui.column().classes("gap-1"):
            ui.label("Asset partition status").classes(
                "text-3xl font-semibold text-slate-900"
            )
            ui.label(
                "Inspect materialized, active, failed, skipped, and never-run partitions."
            ).classes("text-sm text-slate-500")


class StatusSummary(UIElem):
    STATUSES = ("materialized", "materializing", "failed", "skipped", "never-run")

    def __init__(self) -> None:
        self.labels: dict[str, Label] = {}

    def render(self) -> None:
        with ui.row().classes("w-full gap-3 flex-wrap"):
            for status in self.STATUSES:
                with ui.card().classes("min-w-36 px-4 py-3 shadow-none border"):
                    ui.label(status).classes(
                        "text-xs uppercase tracking-wide text-slate-500"
                    )
                    self.labels[status] = ui.label("0").classes(
                        "text-2xl font-semibold text-slate-900"
                    )

    def update(self, rows: list[AssetStatusRow]) -> None:
        counts = {status: 0 for status in self.STATUSES}
        for row in rows:
            counts[row["status"]] += 1
        for status, label in self.labels.items():
            label.set_text(str(counts[status]))


class AssetsStatusTable(UIElem):
    COLUMNS = [
        {"name": "asset", "label": "Asset", "field": "asset", "sortable": True},
        {
            "name": "partition",
            "label": "Partition",
            "field": "partition",
            "sortable": True,
        },
        {
            "name": "update_timestamp",
            "label": "Updated (UTC)",
            "field": "update_timestamp",
            "sortable": True,
        },
        {"name": "status", "label": "Status", "field": "status", "sortable": True},
        {
            "name": "skip_reason",
            "label": "Skip reason",
            "field": "skip_reason",
            "sortable": True,
        },
        {
            "name": "missing_files",
            "label": "Missing files",
            "field": "missing_files",
        },
    ]

    def __init__(self) -> None:
        self.table: Table

    def render(self) -> None:
        self.table = ui.table(
            columns=self.COLUMNS,
            rows=[],
            row_key="partition",
            pagination={"rowsPerPage": 25, "sortBy": "partition"},
        ).classes("w-full shadow-none border rounded-lg")
        self.table.props("flat bordered separator=horizontal wrap-cells")
        self.table.add_slot(
            "body-cell-status",
            """
            <q-td :props="props">
              <q-badge
                :color="({
                  'materialized': 'positive',
                  'materializing': 'info',
                  'failed': 'negative',
                  'skipped': 'warning',
                  'never-run': 'grey-7',
                })[props.value]"
                :label="props.value"
                outline
              />
            </q-td>
            """,
        )

    def set_rows(self, rows: list[AssetStatusRow]) -> None:
        self.table.rows = rows
        self.table.update()

    def set_filter(self, value: str) -> None:
        self.table.filter = value


class AssetToolbar(UIElem):
    def __init__(
        self,
        *,
        on_asset_change: Callable[..., object],
        on_refresh: Callable[..., object],
        on_filter_change: Callable[..., object],
    ) -> None:
        self.on_asset_change = on_asset_change
        self.on_refresh = on_refresh
        self.on_filter_change = on_filter_change
        self.asset_select: Select
        self.search: Input
        self.refresh_button: Button

    def render(self) -> None:
        with ui.row().classes("w-full items-end gap-3"):
            self.asset_select = (
                ui.select(
                    options={},
                    label="Asset",
                    on_change=self.on_asset_change,
                )
                .props("outlined use-input input-debounce=0")
                .classes("grow min-w-72")
            )
            self.search = (
                ui.input(
                    label="Filter rows",
                    placeholder="Partition, status, or reason",
                    on_change=self.on_filter_change,
                )
                .props("outlined clearable debounce=250")
                .classes("w-80")
            )
            self.refresh_button = ui.button(
                "Refresh", icon="refresh", on_click=self.on_refresh
            ).props("unelevated")

    def set_assets(self, assets: list[AssetOption]) -> None:
        self.asset_select.options = {
            str(index): asset.label for index, asset in enumerate(assets)
        }
        self.asset_select.update()

    def set_loading(self, loading: bool) -> None:
        self.asset_select.set_enabled(not loading)
        self.refresh_button.set_enabled(not loading)


class AssetsStatusView(UIElem):
    def __init__(self, data_source: DagsterAssetsDataSource | None = None) -> None:
        self.data_source = data_source or DagsterAssetsDataSource()
        self.assets: list[AssetOption] = []
        self.toolbar: AssetToolbar
        self.summary: StatusSummary
        self.table: AssetsStatusTable
        self.loading_label: Label

    def render(self) -> None:
        with ui.column().classes("w-full max-w-screen-2xl mx-auto p-6 gap-5"):
            PageHeader().build()
            self.toolbar = AssetToolbar(
                on_asset_change=self._on_asset_change,
                on_refresh=self._refresh,
                on_filter_change=self._on_filter_change,
            ).build()
            self.loading_label = ui.label().classes("text-sm text-slate-500")
            self.summary = StatusSummary().build()
            self.table = AssetsStatusTable().build()
        ui.timer(0, self._load_assets, once=True)

    async def _load_assets(self) -> None:
        self._set_loading(True, "Loading assets…")
        try:
            self.assets = await run.io_bound(self.data_source.list_assets)
            self.toolbar.set_assets(self.assets)
            if self.assets:
                self.toolbar.asset_select.value = "0"
                self.toolbar.asset_select.update()
                await self._load_asset(0)
            else:
                self.loading_label.set_text("No asset records found.")
        except Exception as exc:
            self._show_error("Could not load assets", exc)
        finally:
            self.toolbar.set_loading(False)

    async def _on_asset_change(self, event: object) -> None:
        value = getattr(event, "value", None)
        if value is not None:
            await self._load_asset(int(value))

    async def _refresh(self) -> None:
        value = self.toolbar.asset_select.value
        if value is not None:
            await self._load_asset(int(value))

    def _on_filter_change(self, event: object) -> None:
        self.table.set_filter(getattr(event, "value", "") or "")

    async def _load_asset(self, asset_index: int) -> None:
        asset = self.assets[asset_index]
        self._set_loading(True, f"Loading partitions for {asset.label}…")
        try:
            rows = await run.io_bound(self.data_source.load_status_rows, asset.path)
            self.table.set_rows(rows)
            self.summary.update(rows)
            self.loading_label.set_text(f"{len(rows):,} partitions")
        except Exception as exc:
            self._show_error(f"Could not load {asset.label}", exc)
        finally:
            self.toolbar.set_loading(False)

    def _set_loading(self, loading: bool, message: str = "") -> None:
        self.toolbar.set_loading(loading)
        if loading:
            self.loading_label.set_text(message)

    def _show_error(self, message: str, exc: Exception) -> None:
        self.loading_label.set_text(f"{message}: {exc}")
        ui.notify(message, type="negative")
