from pydantic import Field

from .base_model import BaseModel


class AllAssetDefinitions(BaseModel):
    asset_nodes: list["AllAssetDefinitionsAssetNodes"] = Field(alias="assetNodes")


class AllAssetDefinitionsAssetNodes(BaseModel):
    asset_key: "AllAssetDefinitionsAssetNodesAssetKey" = Field(alias="assetKey")
    is_partitioned: bool = Field(alias="isPartitioned")
    asset_materializations: list[
        "AllAssetDefinitionsAssetNodesAssetMaterializations"
    ] = Field(alias="assetMaterializations")


class AllAssetDefinitionsAssetNodesAssetKey(BaseModel):
    path: list[str]


class AllAssetDefinitionsAssetNodesAssetMaterializations(BaseModel):
    timestamp: str


AllAssetDefinitions.model_rebuild()
AllAssetDefinitionsAssetNodes.model_rebuild()
