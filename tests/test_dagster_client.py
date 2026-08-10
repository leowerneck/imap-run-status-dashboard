import os
from unittest import TestCase
from unittest.mock import patch

import httpx

from dagster_graphql_client import DagsterGraphQLClient
from query_app.dagster_client import (
    RetryingDagsterGraphQLClient,
    asset_state_batch_size,
    graphql_max_attempts,
    graphql_timeout_seconds,
)


class DagsterClientConfigurationTests(TestCase):
    def test_defaults(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(graphql_timeout_seconds(), 30.0)
            self.assertEqual(graphql_max_attempts(), 2)
            self.assertEqual(asset_state_batch_size(), 100)

    def test_environment_overrides(self) -> None:
        with patch.dict(
            os.environ,
            {
                "DAGSTER_GRAPHQL_TIMEOUT_SECONDS": "45.5",
                "DAGSTER_GRAPHQL_MAX_ATTEMPTS": "3",
                "DAGSTER_ASSET_STATE_BATCH_SIZE": "75",
            },
            clear=True,
        ):
            self.assertEqual(graphql_timeout_seconds(), 45.5)
            self.assertEqual(graphql_max_attempts(), 3)
            self.assertEqual(asset_state_batch_size(), 75)

    def test_invalid_values_are_rejected(self) -> None:
        variables = {
            "DAGSTER_GRAPHQL_TIMEOUT_SECONDS": "0",
            "DAGSTER_GRAPHQL_MAX_ATTEMPTS": "nope",
            "DAGSTER_ASSET_STATE_BATCH_SIZE": "-1",
        }
        functions = {
            "DAGSTER_GRAPHQL_TIMEOUT_SECONDS": graphql_timeout_seconds,
            "DAGSTER_GRAPHQL_MAX_ATTEMPTS": graphql_max_attempts,
            "DAGSTER_ASSET_STATE_BATCH_SIZE": asset_state_batch_size,
        }
        for name, value in variables.items():
            with self.subTest(name=name), patch.dict(
                os.environ, {name: value}, clear=True
            ), self.assertRaises(ValueError):
                functions[name]()

    def test_read_timeout_is_retried(self) -> None:
        request = httpx.Request("POST", "https://dagster.example/graphql")
        response = httpx.Response(200, request=request)
        client = RetryingDagsterGraphQLClient(
            url=str(request.url),
            headers=None,
            timeout_seconds=1,
            max_attempts=2,
        )
        try:
            with patch.object(
                DagsterGraphQLClient,
                "execute",
                side_effect=[httpx.ReadTimeout("slow", request=request), response],
            ) as execute, patch("query_app.dagster_client.sleep"):
                result = client.execute("query { __typename }")
        finally:
            client.http_client.close()

        self.assertIs(result, response)
        self.assertEqual(execute.call_count, 2)
