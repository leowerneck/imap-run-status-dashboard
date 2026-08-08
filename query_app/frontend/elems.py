"""Reusable NiceGUI elements for the Dagster query application."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Self

from nicegui import run, ui
from nicegui.events import GenericEventArguments
from nicegui.elements.button import Button
from nicegui.elements.input import Input
from nicegui.elements.label import Label
from nicegui.elements.select import Select
from nicegui.elements.table import Table

from .data import AssetOption, AssetStatusRow, DagsterAssetsDataSource
from .filtering import is_valid_regex, matches_regex, matches_search_expression
from .partition_time import StalePartitionFiltering, include_partition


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


FilterValue = str | tuple[str, ...]


class ColumnMenu(UIElem):
    """Reusable NiceGUI controls for sorting and filtering one table column."""

    def __init__(
        self,
        *,
        on_sort: Callable[[str, bool], None],
        on_clear_sort: Callable[[], None],
        on_filter: Callable[[str, str, FilterValue], None],
        on_clear_filter: Callable[[str], None],
    ) -> None:
        self.on_sort = on_sort
        self.on_clear_sort = on_clear_sort
        self.on_filter = on_filter
        self.on_clear_filter = on_clear_filter
        self.column = ""

    def render(self) -> None:
        with ui.dialog() as self.dialog, ui.card().classes("w-96 max-w-full"):
            self.title = ui.label().classes("text-lg font-semibold")
            with ui.row().classes("w-full gap-2"):
                ui.button(
                    "Ascending", icon="arrow_upward", on_click=self._sort_ascending
                ).props("flat no-caps")
                ui.button(
                    "Descending",
                    icon="arrow_downward",
                    on_click=self._sort_descending,
                ).props("flat no-caps")
                ui.button("Clear sort", on_click=self._clear_sort).props(
                    "flat no-caps color=grey"
                )

            ui.separator()
            self.mode_select = ui.select(
                options={
                    "pattern": "Pattern",
                    "regex": "Regular expression",
                    "one_of": "One of",
                    "empty": "Is empty",
                    "not_empty": "Is not empty",
                },
                value="pattern",
                label="Filter mode",
                on_change=self._mode_changed,
            ).classes("w-full")
            self.text_input = (
                ui.input(
                    label="Pattern",
                    placeholder="^prefix* -excluded suffix$",
                )
                .props("outlined clearable")
                .classes("w-full")
            )
            self.pattern_help = ui.label(
                "Use * for anything, ** for anything except _, ^/$ to anchor, "
                "- to exclude, and spaces for AND."
            ).classes("text-xs text-slate-500")
            self.status_select = (
                ui.select(
                    options=list(StatusSummary.STATUSES),
                    label="Statuses",
                    multiple=True,
                )
                .props("outlined use-chips")
                .classes("w-full")
            )

            with ui.row().classes("w-full justify-end gap-2"):
                ui.button("Clear filter", on_click=self._clear_filter).props(
                    "flat no-caps color=grey"
                )
                ui.button("Cancel", on_click=self.dialog.close).props("flat no-caps")
                ui.button("Apply", on_click=self._apply_filter).props(
                    "unelevated no-caps"
                )

    def open(
        self,
        *,
        column: str,
        label: str,
        current_filter: tuple[str, FilterValue] | None,
    ) -> None:
        self.column = column
        self.title.set_text(label)
        mode, value = current_filter or ("pattern", "")
        self.mode_select.options = {
            "pattern": "Pattern",
            "regex": "Regular expression",
            **({"one_of": "One of"} if column == "status" else {}),
            "empty": "Is empty",
            "not_empty": "Is not empty",
        }
        self.mode_select.update()
        self.mode_select.set_value(mode)
        if column == "status":
            selected = (
                list(value) if isinstance(value, tuple) else ([value] if value else [])
            )
            self.status_select.set_value(selected)
        else:
            self.text_input.set_value(value if isinstance(value, str) else "")
        self._update_filter_control_visibility()
        self.dialog.open()

    def _mode_changed(self) -> None:
        self._update_filter_control_visibility()

    def _update_filter_control_visibility(self) -> None:
        text_mode = self.mode_select.value in {"pattern", "regex"}
        self.text_input.set_visibility(text_mode)
        self.pattern_help.set_visibility(self.mode_select.value == "pattern")
        self.status_select.set_visibility(self.mode_select.value == "one_of")

    def _sort_ascending(self) -> None:
        self.on_sort(self.column, False)
        self.dialog.close()

    def _sort_descending(self) -> None:
        self.on_sort(self.column, True)
        self.dialog.close()

    def _clear_sort(self) -> None:
        self.on_clear_sort()
        self.dialog.close()

    def _apply_filter(self) -> None:
        mode = str(self.mode_select.value)
        if mode == "one_of":
            value: FilterValue = tuple(self.status_select.value or [])
        elif mode == "empty":
            value = "(empty)"
        elif mode == "not_empty":
            value = "(not empty)"
        else:
            value = str(self.text_input.value or "")
        if mode == "regex" and not is_valid_regex(str(value)):
            ui.notify("Invalid regular expression", type="negative")
            return
        if mode not in {"pattern", "regex", "one_of"} or value:
            self.on_filter(self.column, mode, value)
        else:
            self.on_clear_filter(self.column)
        self.dialog.close()

    def _clear_filter(self) -> None:
        self.on_clear_filter(self.column)
        self.dialog.close()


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
        self.stale_partition_filter = StalePartitionFiltering.ACTIVE_ONLY
        self.window_start: datetime | None = None
        self.window_end: datetime | None = None
        self.column_filters: dict[str, tuple[str, FilterValue]] = {}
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
            <q-th
              :props="props"
              class="cursor-pointer"
              @click="$parent.$emit('header-click', {column: props.col.name})"
            >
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
            </q-th>
            """,
        )
        self.table.on("header-click", self._on_header_click)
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
        self.column_menu = ColumnMenu(
            on_sort=self._set_sort,
            on_clear_sort=lambda: self._set_sort("", descending=False),
            on_filter=self._set_column_filter,
            on_clear_filter=self._clear_column_filter,
        ).build()

    def set_rows(self, rows: list[AssetStatusRow]) -> None:
        self.all_rows = rows
        self._apply_filters()

    def set_visible_statuses(self, statuses: set[str]) -> None:
        self.visible_statuses = statuses
        self._apply_filters()

    def set_stale_partition_filter(self, mode: StalePartitionFiltering) -> None:
        self.stale_partition_filter = mode
        self._apply_filters()

    def set_activity_window(self, start: datetime, end: datetime) -> None:
        self.window_start = start
        self.window_end = end
        self._apply_filters()

    def rows_in_stale_scope(self) -> list[AssetStatusRow]:
        return [row for row in self.all_rows if self._matches_stale_filter(row)]

    def _apply_filters(self) -> None:
        self.table.rows = [
            row
            for row in self.all_rows
            if self._matches_stale_filter(row)
            and row["status"] in self.visible_statuses
            and self._matches_column_filters(row)
        ]
        self.table.update()

    def set_filter(self, value: str) -> None:
        self.table.filter = value

    def _matches_stale_filter(self, row: AssetStatusRow) -> bool:
        if self.window_start is None or self.window_end is None:
            return True
        return include_partition(
            row["partition"],
            row["status"],
            mode=self.stale_partition_filter,
            window_start=self.window_start,
            window_end=self.window_end,
        )

    def _matches_column_filters(self, row: AssetStatusRow) -> bool:
        for column, (mode, expected) in self.column_filters.items():
            actual = str(row[column])
            if mode == "pattern" and isinstance(expected, str):
                if not matches_search_expression(actual, expected):
                    return False
            if mode == "regex" and isinstance(expected, str):
                if not matches_regex(actual, expected):
                    return False
            if mode == "one_of" and actual not in expected:
                return False
            if mode == "empty" and actual:
                return False
            if mode == "not_empty" and not actual:
                return False
        return True

    def _on_header_click(self, event: GenericEventArguments) -> None:
        column = str(event.args["column"])
        definition = next(item for item in self.columns if item["name"] == column)
        self.column_menu.open(
            column=column,
            label=str(definition["label"]),
            current_filter=self.column_filters.get(column),
        )

    def _set_column_filter(self, column: str, mode: str, value: FilterValue) -> None:
        self.column_filters[column] = (mode, value)
        self._refresh_column_metadata()
        self._apply_filters()

    def _clear_column_filter(self, column: str) -> None:
        self.column_filters.pop(column, None)
        self._refresh_column_metadata()
        self._apply_filters()

    def _set_sort(self, column: str, descending: bool) -> None:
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
            current_filter = self.column_filters.get(name)
            if current_filter is None:
                filter_value = ""
            elif isinstance(current_filter[1], tuple):
                filter_value = ", ".join(current_filter[1])
            else:
                filter_value = current_filter[1]
            column["filter_value"] = filter_value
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
        on_stale_filter_change: Callable[..., object],
        on_refresh: Callable[..., object],
        on_filter_change: Callable[..., object],
    ) -> None:
        self.on_asset_change = on_asset_change
        self.on_window_change = on_window_change
        self.on_stale_filter_change = on_stale_filter_change
        self.on_refresh = on_refresh
        self.on_filter_change = on_filter_change
        self.asset_select: Select
        self.window_select: Select
        self.stale_filter_select: Select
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
            self.stale_filter_select = (
                ui.select(
                    options={
                        StalePartitionFiltering.SHOW_ALL.value: "Show all",
                        StalePartitionFiltering.ACTIVE_ONLY.value: "Active only",
                        StalePartitionFiltering.HIDE_ALL.value: "Hide all",
                    },
                    value=StalePartitionFiltering.ACTIVE_ONLY.value,
                    label="Stale partition filtering",
                    on_change=self.on_stale_filter_change,
                )
                .props("outlined")
                .classes("w-56")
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
        self.stale_filter_select.set_enabled(not loading)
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
                on_stale_filter_change=self._on_stale_filter_change,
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

    def _on_stale_filter_change(self, event: object) -> None:
        value = getattr(event, "value", None)
        if value is None:
            return
        self.table.set_stale_partition_filter(StalePartitionFiltering(str(value)))
        self.summary.update(self.table.rows_in_stale_scope())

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

        window_end = datetime.now(UTC)
        window_start = window_end - timedelta(hours=self.window_hours)
        self.table.set_activity_window(window_start, window_end)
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
            self.summary.update(self.table.rows_in_stale_scope())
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
