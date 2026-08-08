from nicegui import ui

from .elems import AssetsStatusView, UIElem


class AppView(UIElem):
    def render(self) -> None:
        self.assets_status_view = AssetsStatusView().build()


def main():
    app_view = AppView().build()


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(main)
