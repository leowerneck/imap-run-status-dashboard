from .base_model import BaseModel


class AssetKeyInput(BaseModel):
    path: list[str]
