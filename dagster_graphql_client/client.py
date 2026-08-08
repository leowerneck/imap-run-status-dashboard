from typing import Any, Optional, Union

from .asset_records import AssetRecords
from .asset_status import AssetStatus
from .base_client import BaseClient
from .base_model import UNSET, UnsetType
from .input_types import AssetKeyInput
from .recent_failed_runs import RecentFailedRuns


def gql(q: str) -> str:
    return q


class DagsterGraphQLClient(BaseClient):
    def asset_records(
        self, limit: int, cursor: Union[Optional[str], UnsetType] = UNSET, **kwargs: Any
    ) -> AssetRecords:
        query = gql("""
            query AssetRecords($cursor: String, $limit: Int!) {
              assetRecordsOrError(cursor: $cursor, limit: $limit) {
                __typename
                ... on AssetRecordConnection {
                  assets {
                    key {
                      path
                    }
                  }
                  cursor
                }
                ... on PythonError {
                  message
                  stack
                }
              }
            }
            """)
        variables: dict[str, object] = {"cursor": cursor, "limit": limit}
        response = self.execute(
            query=query, operation_name="AssetRecords", variables=variables, **kwargs
        )
        data = self.get_data(response)
        return AssetRecords.model_validate(data)

    def asset_status(
        self, asset_keys: list[AssetKeyInput], **kwargs: Any
    ) -> AssetStatus:
        query = gql("""
            query AssetStatus($assetKeys: [AssetKeyInput!]!) {
              assetNodes(assetKeys: $assetKeys, loadMaterializations: true) {
                assetKey {
                  path
                }
                assetMaterializations(limit: 1) {
                  timestamp
                  runId
                }
                partitionStats {
                  numPartitions
                  numMaterialized
                  numFailed
                  numMaterializing
                }
              }
            }
            """)
        variables: dict[str, object] = {"assetKeys": asset_keys}
        response = self.execute(
            query=query, operation_name="AssetStatus", variables=variables, **kwargs
        )
        data = self.get_data(response)
        return AssetStatus.model_validate(data)

    def recent_failed_runs(
        self,
        since: float,
        limit: int,
        cursor: Union[Optional[str], UnsetType] = UNSET,
        **kwargs: Any,
    ) -> RecentFailedRuns:
        query = gql("""
            query RecentFailedRuns($since: Float!, $cursor: String, $limit: Int!) {
              runsOrError(
                filter: {statuses: [FAILURE], updatedAfter: $since}
                cursor: $cursor
                limit: $limit
              ) {
                __typename
                ... on Runs {
                  results {
                    runId
                    jobName
                    status
                    startTime
                    endTime
                    updateTime
                  }
                }
                ... on InvalidPipelineRunsFilterError {
                  message
                }
                ... on PythonError {
                  message
                  stack
                }
              }
            }
            """)
        variables: dict[str, object] = {
            "since": since,
            "cursor": cursor,
            "limit": limit,
        }
        response = self.execute(
            query=query,
            operation_name="RecentFailedRuns",
            variables=variables,
            **kwargs,
        )
        data = self.get_data(response)
        return RecentFailedRuns.model_validate(data)
