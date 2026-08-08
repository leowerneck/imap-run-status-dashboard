from typing import Self

from nicegui import ui

from abc import ABC, abstractmethod


class UIElem(ABC):
    @abstractmethod
    def render(self) -> None:
        """Create the ui element."""

    def build(self) -> Self:
        self.render()
        return self


class AssetsStatusView(UIElem):
    def render(self) -> None:
        ui.label("TODO -- AssetsStatusView")
