"""Reusable NiceGUI elements for the Dagster query application."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Self

from nicegui import run, ui
from nicegui.events import GenericEventArguments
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
                "Inspect materialized, active, failed, skipped, and not-run partitions."
            ).classes("text-sm text-slate-500")


class StatusFilterCard(UIElem):
    ACTIVE_CLASSES = {
        "materialized": "border-green-400 bg-green-50 text-green-900",
        "materializing": "border-blue-400 bg-blue-50 text-blue-900",
        "failed": "border-red-400 bg-red-50 text-red-900",
        "skipped": "border-amber-400 bg-amber-50 text-amber-900",
        "not-run": "border-slate-400 bg-slate-100 text-slate-900",
    }
    BASE_CLASSES = (
        "min-w-36 px-4 py-3 shadow-none border-2 cursor-pointer "
        "select-none transition-all duration-150"
    )
    INACTIVE_CLASSES = "border-slate-200 bg-white text-slate-400 opacity-50"

    def __init__(self, status: str, on_toggle: Callable[[str], None]) -> None:
        self.status = status
        self.on_toggle = on_toggle
        self.active = status != "not-run"
        self.count_label: Label

    def render(self) -> None:
        self.card = ui.card().classes(self._classes())
        self.card.props("role=button tabindex=0")
        self.card.tooltip(f"Toggle {self.status} partitions")
        self.card.on("click", self._toggle)
        with self.card:
            ui.label(self.status).classes("text-xs uppercase tracking-wide")
            self.count_label = ui.label("0").classes("text-2xl font-semibold")

    def set_count(self, count: int) -> None:
        self.count_label.set_text(str(count))

    def _toggle(self) -> None:
        self.active = not self.active
        self.card.classes(replace=self._classes())
        self.on_toggle(self.status)

    def _classes(self) -> str:
        state_classes = (
            self.ACTIVE_CLASSES[self.status] if self.active else self.INACTIVE_CLASSES
        )
        return f"{self.BASE_CLASSES} {state_classes}"


class StatusSummary(UIElem):
    STATUSES = ("materialized", "materializing", "failed", "skipped", "not-run")

    def __init__(self, on_change: Callable[[set[str]], None]) -> None:
        self.on_change = on_change
        self.cards: dict[str, StatusFilterCard] = {}

    def render(self) -> None:
        with ui.row().classes("w-full gap-3 flex-wrap"):
            for status in self.STATUSES:
                self.cards[status] = StatusFilterCard(
                    status, self._status_toggled
                ).build()

    def update(self, rows: list[AssetStatusRow]) -> None:
        counts = {status: 0 for status in self.STATUSES}
        for row in rows:
            counts[row["status"]] += 1
        for status, card in self.cards.items():
            card.set_count(counts[status])

    def _status_toggled(self, _status: str) -> None:
        self.on_change({status for status, card in self.cards.items() if card.active})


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
        self.all_rows: list[AssetStatusRow] = []
        self.visible_statuses = set(StatusSummary.STATUSES) - {"not-run"}
        self.column_filters: dict[str, tuple[str, str]] = {}
        self.sort_column = "asset"
        self.sort_descending = False
        self.columns = [
            {
                **column,
                "sortable": False,
                "filter_value": "",
                "sort_direction": "asc" if column["name"] == "asset" else "",
            }
            for column in self.COLUMNS
        ]

    def render(self) -> None:
        self.table = ui.table(
            columns=self.columns,
            rows=[],
            row_key="row_id",
            pagination={"rowsPerPage": 25, "sortBy": "asset"},
        ).classes("w-full shadow-none border rounded-lg")
        self.table.props("flat bordered separator=horizontal wrap-cells")
        self.table.add_slot(
            "header-cell",
            """
            <q-th :props="props" class="cursor-pointer">
              <div class="row items-center no-wrap q-gutter-xs">
                <span>{{ props.col.label }}</span>
                <q-icon
                  v-if="props.col.filter_value"
                  name="filter_alt"
                  color="primary"
                  size="xs"
                />
                <q-icon
                  v-if="props.col.sort_direction"
                  :name="props.col.sort_direction === 'asc' ? 'arrow_upward' : 'arrow_downward'"
                  color="primary"
                  size="xs"
                />
                <q-icon name="expand_more" size="xs" />
              </div>
              <q-menu>
                <q-list dense style="min-width: 240px">
                  <q-item
                    clickable v-close-popup
                    @click="$parent.$emit('column-action', {column: props.col.name, action: 'sort_asc'})"
                  >
                    <q-item-section avatar><q-icon name="arrow_upward" /></q-item-section>
                    <q-item-section>Sort ascending</q-item-section>
                  </q-item>
                  <q-item
                    clickable v-close-popup
                    @click="$parent.$emit('column-action', {column: props.col.name, action: 'sort_desc'})"
                  >
                    <q-item-section avatar><q-icon name="arrow_downward" /></q-item-section>
                    <q-item-section>Sort descending</q-item-section>
                  </q-item>
                  <q-item
                    clickable v-close-popup
                    @click="$parent.$emit('column-action', {column: props.col.name, action: 'clear_sort'})"
                  >
                    <q-item-section avatar><q-icon name="sort_by_alpha" /></q-item-section>
                    <q-item-section>Clear sorting</q-item-section>
                  </q-item>
                  <q-separator />
                  <div class="q-pa-sm" @click.stop>
                    <q-input
                      dense outlined clearable debounce="250"
                      label="Contains"
                      :model-value="props.col.filter_value"
                      @update:model-value="$parent.$emit('column-filter', {column: props.col.name, value: $event})"
                    />
                  </div>
                  <template v-if="props.col.name === 'status'">
                    <q-item-label header>Choose status</q-item-label>
                    <q-item
                      v-for="status in ['materialized', 'materializing', 'failed', 'skipped', 'not-run']"
                      :key="status" clickable v-close-popup
                      @click="$parent.$emit('column-filter', {column: props.col.name, value: status})"
                    >
                      <q-item-section>{{ status }}</q-item-section>
                    </q-item>
                  </template>
                  <q-separator />
                  <q-item
                    clickable v-close-popup
                    @click="$parent.$emit('column-action', {column: props.col.name, action: 'filter_empty'})"
                  >
                    <q-item-section>Show empty values</q-item-section>
                  </q-item>
                  <q-item
                    clickable v-close-popup
                    @click="$parent.$emit('column-action', {column: props.col.name, action: 'filter_not_empty'})"
                  >
                    <q-item-section>Show non-empty values</q-item-section>
                  </q-item>
                  <q-item
                    clickable v-close-popup
                    @click="$parent.$emit('column-action', {column: props.col.name, action: 'clear_filter'})"
                  >
                    <q-item-section avatar><q-icon name="filter_alt_off" /></q-item-section>
                    <q-item-section>Clear filter</q-item-section>
                  </q-item>
                </q-list>
              </q-menu>
            </q-th>
            """,
        )
        self.table.on("column-action", self._on_column_action)
        self.table.on("column-filter", self._on_column_filter)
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
                  'not-run': 'grey-7',
                })[props.value]"
                :label="props.value"
                outline
              />
            </q-td>
            """,
        )

    def set_rows(self, rows: list[AssetStatusRow]) -> None:
        self.all_rows = rows
        self._apply_filters()

    def set_visible_statuses(self, statuses: set[str]) -> None:
        self.visible_statuses = statuses
        self._apply_filters()

    def _apply_filters(self) -> None:
        self.table.rows = [
            row
            for row in self.all_rows
            if row["status"] in self.visible_statuses
            and self._matches_column_filters(row)
        ]
        self.table.update()

    def set_filter(self, value: str) -> None:
        self.table.filter = value

    def _matches_column_filters(self, row: AssetStatusRow) -> bool:
        for column, (mode, expected) in self.column_filters.items():
            actual = str(row[column])
            if mode == "contains" and expected.casefold() not in actual.casefold():
                return False
            if mode == "empty" and actual:
                return False
            if mode == "not_empty" and not actual:
                return False
        return True

    def _on_column_filter(self, event: GenericEventArguments) -> None:
        args = event.args
        column = str(args["column"])
        value = str(args.get("value") or "")
        if value:
            self.column_filters[column] = ("contains", value)
        else:
            self.column_filters.pop(column, None)
        self._refresh_column_metadata()
        self._apply_filters()

    def _on_column_action(self, event: GenericEventArguments) -> None:
        args = event.args
        column = str(args["column"])
        action = str(args["action"])
        if action == "sort_asc":
            self._set_sort(column, descending=False)
        elif action == "sort_desc":
            self._set_sort(column, descending=True)
        elif action == "clear_sort":
            self._set_sort("", descending=False)
        elif action == "filter_empty":
            self.column_filters[column] = ("empty", "(empty)")
            self._refresh_column_metadata()
            self._apply_filters()
        elif action == "filter_not_empty":
            self.column_filters[column] = ("not_empty", "(not empty)")
            self._refresh_column_metadata()
            self._apply_filters()
        elif action == "clear_filter":
            self.column_filters.pop(column, None)
            self._refresh_column_metadata()
            self._apply_filters()

    def _set_sort(self, column: str, *, descending: bool) -> None:
        self.sort_column = column
        self.sort_descending = descending
        pagination = dict(self.table.pagination)
        pagination["sortBy"] = column or None
        pagination["descending"] = descending
        self.table.pagination = pagination
        self._refresh_column_metadata()
        self.table.update()

    def _refresh_column_metadata(self) -> None:
        for column in self.columns:
            name = str(column["name"])
            column["filter_value"] = self.column_filters.get(name, ("", ""))[1]
            column["sort_direction"] = (
                ("desc" if self.sort_descending else "asc")
                if name == self.sort_column
                else ""
            )
        self.table.columns = self.columns


class AssetToolbar(UIElem):
    def __init__(
        self,
        *,
        on_asset_change: Callable[..., object],
        on_window_change: Callable[..., object],
        on_refresh: Callable[..., object],
        on_filter_change: Callable[..., object],
    ) -> None:
        self.on_asset_change = on_asset_change
        self.on_window_change = on_window_change
        self.on_refresh = on_refresh
        self.on_filter_change = on_filter_change
        self.asset_select: Select
        self.window_select: Select
        self.search: Input
        self.refresh_button: Button

    def render(self) -> None:
        with ui.row().classes("w-full items-end gap-3"):
            self.asset_select = (
                ui.select(
                    options={},
                    label="Asset scope",
                    on_change=self.on_asset_change,
                )
                .props("outlined use-input input-debounce=0")
                .classes("grow min-w-72")
            )
            self.window_select = (
                ui.select(
                    options={
                        24: "Past 24 hours",
                        72: "Past 3 days",
                        168: "Past 7 days",
                        720: "Past 30 days",
                    },
                    value=72,
                    label="Activity window",
                    on_change=self.on_window_change,
                )
                .props("outlined")
                .classes("w-48")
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
            "all": "All assets",
            **{str(index): asset.label for index, asset in enumerate(assets)},
        }
        self.asset_select.update()

    def set_loading(self, loading: bool) -> None:
        self.asset_select.set_enabled(not loading)
        self.window_select.set_enabled(not loading)
        self.refresh_button.set_enabled(not loading)


class AssetsStatusView(UIElem):
    def __init__(self, data_source: DagsterAssetsDataSource | None = None) -> None:
        self.data_source = data_source or DagsterAssetsDataSource()
        self.assets: list[AssetOption] = []
        self.window_hours = 72
        self.toolbar: AssetToolbar
        self.summary: StatusSummary
        self.table: AssetsStatusTable
        self.loading_label: Label

    def render(self) -> None:
        with ui.column().classes("w-full max-w-screen-2xl mx-auto p-6 gap-5"):
            PageHeader().build()
            self.toolbar = AssetToolbar(
                on_asset_change=self._on_asset_change,
                on_window_change=self._on_window_change,
                on_refresh=self._refresh,
                on_filter_change=self._on_filter_change,
            ).build()
            self.loading_label = ui.label().classes("text-sm text-slate-500")
            self.summary = StatusSummary(
                on_change=self._on_status_filter_change
            ).build()
            self.table = AssetsStatusTable().build()
        ui.timer(0, self._load_assets, once=True)

    async def _load_assets(self) -> None:
        self._set_loading(True, "Loading assets…")
        try:
            self.assets = await run.io_bound(self.data_source.list_assets)
            self.toolbar.set_assets(self.assets)
            if self.assets:
                self.toolbar.asset_select.value = "all"
                self.toolbar.asset_select.update()
                await self._load_scope("all")
            else:
                self.loading_label.set_text("No asset records found.")
        except Exception as exc:
            self._show_error("Could not load assets", exc)
        finally:
            self.toolbar.set_loading(False)

    async def _on_asset_change(self, event: object) -> None:
        value = getattr(event, "value", None)
        if value is not None:
            await self._load_scope(str(value))

    async def _refresh(self) -> None:
        value = self.toolbar.asset_select.value
        if value is not None:
            await self._load_scope(str(value))

    async def _on_window_change(self, event: object) -> None:
        value = getattr(event, "value", None)
        if value is None:
            return
        self.window_hours = int(value)
        scope = self.toolbar.asset_select.value
        if scope is not None:
            await self._load_scope(str(scope))

    def _on_filter_change(self, event: object) -> None:
        self.table.set_filter(getattr(event, "value", "") or "")

    def _on_status_filter_change(self, statuses: set[str]) -> None:
        self.table.set_visible_statuses(statuses)

    async def _load_scope(self, scope: str) -> None:
        if scope == "all":
            label = "all assets"
            assets = tuple(self.assets)
        else:
            asset = self.assets[int(scope)]
            label = asset.label
            assets = (asset,)

        self._set_loading(
            True,
            f"Loading the past {self.window_hours} hours for {label}…",
        )
        try:
            rows = await run.io_bound(
                self.data_source.load_recent_status_rows,
                hours=self.window_hours,
                assets=assets,
            )
            self.table.set_rows(rows)
            self.summary.update(rows)
            self.loading_label.set_text(
                f"{len(rows):,} active partitions in the past {self.window_hours} hours"
            )
        except Exception as exc:
            self._show_error(f"Could not load {label}", exc)
        finally:
            self.toolbar.set_loading(False)

    def _set_loading(self, loading: bool, message: str = "") -> None:
        self.toolbar.set_loading(loading)
        if loading:
            self.loading_label.set_text(message)

    def _show_error(self, message: str, exc: Exception) -> None:
        self.loading_label.set_text(f"{message}: {exc}")
        ui.notify(message, type="negative")
