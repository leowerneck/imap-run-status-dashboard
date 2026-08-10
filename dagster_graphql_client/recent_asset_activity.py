from typing import Annotated, Literal, Optional, Union

from pydantic import Field

from .base_model import BaseModel
from .enums import (
    AssetMaterializationFailureReason,
    AssetMaterializationFailureType,
    RunStatus,
)


class RecentAssetActivity(BaseModel):
    runs_or_error: Union[
        "RecentAssetActivityRunsOrErrorRuns",
        "RecentAssetActivityRunsOrErrorInvalidPipelineRunsFilterError",
        "RecentAssetActivityRunsOrErrorPythonError",
    ] = Field(alias="runsOrError", discriminator="typename__")


class RecentAssetActivityRunsOrErrorRuns(BaseModel):
    typename__: Literal["Runs"] = Field(alias="__typename")
    results: list["RecentAssetActivityRunsOrErrorRunsResults"]


class RecentAssetActivityRunsOrErrorRunsResults(BaseModel):
    run_id: str = Field(alias="runId")
    status: RunStatus
    update_time: Optional[float] = Field(alias="updateTime")
    tags: list["RecentAssetActivityRunsOrErrorRunsResultsTags"]
    asset_selection: Optional[
        list["RecentAssetActivityRunsOrErrorRunsResultsAssetSelection"]
    ] = Field(alias="assetSelection")
    event_connection: "RecentAssetActivityRunsOrErrorRunsResultsEventConnection" = (
        Field(alias="eventConnection")
    )


class RecentAssetActivityRunsOrErrorRunsResultsTags(BaseModel):
    key: str
    value: str


class RecentAssetActivityRunsOrErrorRunsResultsAssetSelection(BaseModel):
    path: list[str]


class RecentAssetActivityRunsOrErrorRunsResultsEventConnection(BaseModel):
    events: list[
        Annotated[
            Union[
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepFailureEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepInputEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepOutputEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepSkippedEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepStartEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepSuccessEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepUpForRetryEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepRestartEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsHealthChangedEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsLogMessageEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsResourceInitFailureEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsResourceInitStartedEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsResourceInitSuccessEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunFailureEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunStartEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunEnqueuedEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunDequeuedEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunStartingEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunCancelingEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunCanceledEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunSuccessEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsStepWorkerStartedEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsStepWorkerStartingEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsHandledOutputEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsLoadedInputEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsLogsCapturedEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsObjectStoreOperationEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsStepExpectationResultEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsMaterializationEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsObservationEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsFailedToMaterializeEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsEngineEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsHookCompletedEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsHookSkippedEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsHookErroredEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAlertStartEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAlertSuccessEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAlertFailureEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAssetMaterializationPlannedEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAssetCheckEvaluationPlannedEvent",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAssetCheckEvaluationEvent",
            ],
            Field(discriminator="typename__"),
        ]
    ]
    cursor: str
    has_more: bool = Field(alias="hasMore")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepFailureEvent(
    BaseModel
):
    typename__: Literal["ExecutionStepFailureEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepInputEvent(
    BaseModel
):
    typename__: Literal["ExecutionStepInputEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepOutputEvent(
    BaseModel
):
    typename__: Literal["ExecutionStepOutputEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepSkippedEvent(
    BaseModel
):
    typename__: Literal["ExecutionStepSkippedEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepStartEvent(
    BaseModel
):
    typename__: Literal["ExecutionStepStartEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepSuccessEvent(
    BaseModel
):
    typename__: Literal["ExecutionStepSuccessEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepUpForRetryEvent(
    BaseModel
):
    typename__: Literal["ExecutionStepUpForRetryEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsExecutionStepRestartEvent(
    BaseModel
):
    typename__: Literal["ExecutionStepRestartEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsHealthChangedEvent(
    BaseModel
):
    typename__: Literal["HealthChangedEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsLogMessageEvent(
    BaseModel
):
    typename__: Literal["LogMessageEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsResourceInitFailureEvent(
    BaseModel
):
    typename__: Literal["ResourceInitFailureEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsResourceInitStartedEvent(
    BaseModel
):
    typename__: Literal["ResourceInitStartedEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsResourceInitSuccessEvent(
    BaseModel
):
    typename__: Literal["ResourceInitSuccessEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunFailureEvent(
    BaseModel
):
    typename__: Literal["RunFailureEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunStartEvent(
    BaseModel
):
    typename__: Literal["RunStartEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunEnqueuedEvent(
    BaseModel
):
    typename__: Literal["RunEnqueuedEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunDequeuedEvent(
    BaseModel
):
    typename__: Literal["RunDequeuedEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunStartingEvent(
    BaseModel
):
    typename__: Literal["RunStartingEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunCancelingEvent(
    BaseModel
):
    typename__: Literal["RunCancelingEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunCanceledEvent(
    BaseModel
):
    typename__: Literal["RunCanceledEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsRunSuccessEvent(
    BaseModel
):
    typename__: Literal["RunSuccessEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsStepWorkerStartedEvent(
    BaseModel
):
    typename__: Literal["StepWorkerStartedEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsStepWorkerStartingEvent(
    BaseModel
):
    typename__: Literal["StepWorkerStartingEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsHandledOutputEvent(
    BaseModel
):
    typename__: Literal["HandledOutputEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsLoadedInputEvent(
    BaseModel
):
    typename__: Literal["LoadedInputEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsLogsCapturedEvent(
    BaseModel
):
    typename__: Literal["LogsCapturedEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsObjectStoreOperationEvent(
    BaseModel
):
    typename__: Literal["ObjectStoreOperationEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsStepExpectationResultEvent(
    BaseModel
):
    typename__: Literal["StepExpectationResultEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsMaterializationEvent(
    BaseModel
):
    typename__: Literal["MaterializationEvent"] = Field(alias="__typename")
    run_id: str = Field(alias="runId")
    step_key: Optional[str] = Field(alias="stepKey")
    timestamp: str
    partition: Optional[str]
    asset_key: Optional[
        "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsMaterializationEventAssetKey"
    ] = Field(alias="assetKey")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsMaterializationEventAssetKey(
    BaseModel
):
    path: list[str]


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsObservationEvent(
    BaseModel
):
    typename__: Literal["ObservationEvent"] = Field(alias="__typename")
    run_id: str = Field(alias="runId")
    step_key: Optional[str] = Field(alias="stepKey")
    timestamp: str
    partition: Optional[str]
    asset_key: Optional[
        "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsObservationEventAssetKey"
    ] = Field(alias="assetKey")
    metadata_entries: list[
        Annotated[
            Union[
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsObservationEventMetadataEntriesMetadataEntry",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsObservationEventMetadataEntriesTextMetadataEntry",
            ],
            Field(discriminator="typename__"),
        ]
    ] = Field(alias="metadataEntries")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsObservationEventAssetKey(
    BaseModel
):
    path: list[str]


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsObservationEventMetadataEntriesMetadataEntry(
    BaseModel
):
    typename__: Literal[
        "AssetMetadataEntry",
        "BoolMetadataEntry",
        "CodeReferencesMetadataEntry",
        "FloatMetadataEntry",
        "IntMetadataEntry",
        "JobMetadataEntry",
        "JsonMetadataEntry",
        "MarkdownMetadataEntry",
        "MetadataEntry",
        "NotebookMetadataEntry",
        "NullMetadataEntry",
        "PathMetadataEntry",
        "PipelineRunMetadataEntry",
        "PoolMetadataEntry",
        "PythonArtifactMetadataEntry",
        "TableColumnLineageMetadataEntry",
        "TableMetadataEntry",
        "TableSchemaMetadataEntry",
        "TimestampMetadataEntry",
        "UrlMetadataEntry",
    ] = Field(alias="__typename")
    label: str


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsObservationEventMetadataEntriesTextMetadataEntry(
    BaseModel
):
    typename__: Literal["TextMetadataEntry"] = Field(alias="__typename")
    label: str
    text: str


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsFailedToMaterializeEvent(
    BaseModel
):
    typename__: Literal["FailedToMaterializeEvent"] = Field(alias="__typename")
    run_id: str = Field(alias="runId")
    step_key: Optional[str] = Field(alias="stepKey")
    timestamp: str
    partition: Optional[str]
    asset_key: Optional[
        "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsFailedToMaterializeEventAssetKey"
    ] = Field(alias="assetKey")
    materialization_failure_type: AssetMaterializationFailureType = Field(
        alias="materializationFailureType"
    )
    materialization_failure_reason: AssetMaterializationFailureReason = Field(
        alias="materializationFailureReason"
    )
    metadata_entries: list[
        Annotated[
            Union[
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsFailedToMaterializeEventMetadataEntriesMetadataEntry",
                "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsFailedToMaterializeEventMetadataEntriesTextMetadataEntry",
            ],
            Field(discriminator="typename__"),
        ]
    ] = Field(alias="metadataEntries")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsFailedToMaterializeEventAssetKey(
    BaseModel
):
    path: list[str]


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsFailedToMaterializeEventMetadataEntriesMetadataEntry(
    BaseModel
):
    typename__: Literal[
        "AssetMetadataEntry",
        "BoolMetadataEntry",
        "CodeReferencesMetadataEntry",
        "FloatMetadataEntry",
        "IntMetadataEntry",
        "JobMetadataEntry",
        "JsonMetadataEntry",
        "MarkdownMetadataEntry",
        "MetadataEntry",
        "NotebookMetadataEntry",
        "NullMetadataEntry",
        "PathMetadataEntry",
        "PipelineRunMetadataEntry",
        "PoolMetadataEntry",
        "PythonArtifactMetadataEntry",
        "TableColumnLineageMetadataEntry",
        "TableMetadataEntry",
        "TableSchemaMetadataEntry",
        "TimestampMetadataEntry",
        "UrlMetadataEntry",
    ] = Field(alias="__typename")
    label: str


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsFailedToMaterializeEventMetadataEntriesTextMetadataEntry(
    BaseModel
):
    typename__: Literal["TextMetadataEntry"] = Field(alias="__typename")
    label: str
    text: str


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsEngineEvent(
    BaseModel
):
    typename__: Literal["EngineEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsHookCompletedEvent(
    BaseModel
):
    typename__: Literal["HookCompletedEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsHookSkippedEvent(
    BaseModel
):
    typename__: Literal["HookSkippedEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsHookErroredEvent(
    BaseModel
):
    typename__: Literal["HookErroredEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAlertStartEvent(
    BaseModel
):
    typename__: Literal["AlertStartEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAlertSuccessEvent(
    BaseModel
):
    typename__: Literal["AlertSuccessEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAlertFailureEvent(
    BaseModel
):
    typename__: Literal["AlertFailureEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAssetMaterializationPlannedEvent(
    BaseModel
):
    typename__: Literal["AssetMaterializationPlannedEvent"] = Field(alias="__typename")
    timestamp: str
    asset_key: Optional[
        "RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAssetMaterializationPlannedEventAssetKey"
    ] = Field(alias="assetKey")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAssetMaterializationPlannedEventAssetKey(
    BaseModel
):
    path: list[str]


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAssetCheckEvaluationPlannedEvent(
    BaseModel
):
    typename__: Literal["AssetCheckEvaluationPlannedEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAssetCheckEvaluationEvent(
    BaseModel
):
    typename__: Literal["AssetCheckEvaluationEvent"] = Field(alias="__typename")


class RecentAssetActivityRunsOrErrorInvalidPipelineRunsFilterError(BaseModel):
    typename__: Literal["InvalidPipelineRunsFilterError"] = Field(alias="__typename")
    message: str


class RecentAssetActivityRunsOrErrorPythonError(BaseModel):
    typename__: Literal["PythonError"] = Field(alias="__typename")
    message: str
    stack: list[str]


RecentAssetActivity.model_rebuild()
RecentAssetActivityRunsOrErrorRuns.model_rebuild()
RecentAssetActivityRunsOrErrorRunsResults.model_rebuild()
RecentAssetActivityRunsOrErrorRunsResultsEventConnection.model_rebuild()
RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsMaterializationEvent.model_rebuild()
RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsObservationEvent.model_rebuild()
RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsFailedToMaterializeEvent.model_rebuild()
RecentAssetActivityRunsOrErrorRunsResultsEventConnectionEventsAssetMaterializationPlannedEvent.model_rebuild()
