from typing import Literal, Optional, Union

from pydantic import Field

from .base_model import BaseModel


class FailedPartitionRuns(BaseModel):
    runs_or_error: Union[
        "FailedPartitionRunsRunsOrErrorRuns",
        "FailedPartitionRunsRunsOrErrorInvalidPipelineRunsFilterError",
        "FailedPartitionRunsRunsOrErrorPythonError",
    ] = Field(alias="runsOrError", discriminator="typename__")


class FailedPartitionRunsRunsOrErrorRuns(BaseModel):
    typename__: Literal["Runs"] = Field(alias="__typename")
    results: list["FailedPartitionRunsRunsOrErrorRunsResults"]


class FailedPartitionRunsRunsOrErrorRunsResults(BaseModel):
    run_id: str = Field(alias="runId")
    update_time: Optional[float] = Field(alias="updateTime")
    asset_selection: Optional[
        list["FailedPartitionRunsRunsOrErrorRunsResultsAssetSelection"]
    ] = Field(alias="assetSelection")


class FailedPartitionRunsRunsOrErrorRunsResultsAssetSelection(BaseModel):
    path: list[str]


class FailedPartitionRunsRunsOrErrorInvalidPipelineRunsFilterError(BaseModel):
    typename__: Literal["InvalidPipelineRunsFilterError"] = Field(alias="__typename")
    message: str


class FailedPartitionRunsRunsOrErrorPythonError(BaseModel):
    typename__: Literal["PythonError"] = Field(alias="__typename")
    message: str
    stack: list[str]


FailedPartitionRuns.model_rebuild()
FailedPartitionRunsRunsOrErrorRuns.model_rebuild()
FailedPartitionRunsRunsOrErrorRunsResults.model_rebuild()
