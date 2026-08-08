# Typed Dagster GraphQL client

This project uses [Ariadne Codegen](https://github.com/mirumee/ariadne-codegen)
to generate a synchronous, Pydantic-based Python client for Dagster's GraphQL
API. The generated package is `dagster_graphql_client`.

## Generate the client

Install the locked development dependencies and run code generation:

```console
uv sync --dev
uv run ariadne-codegen
```

`remote_schema_url` in `pyproject.toml` must point to the GraphQL endpoint that
is reachable while codegen runs. The current value expects a Dagster server (or
a tunnel to a hosted deployment) at `http://localhost:3000/graphql`.

If schema introspection requires Dagster Cloud authentication, add the following
entry to `[tool.ariadne-codegen]` and export `DAGSTER_API_TOKEN` before running
codegen:

```toml
remote_schema_headers = { "Dagster-Cloud-Api-Token" = "$DAGSTER_API_TOKEN" }
```

### Use a local schema when introspection is disabled

Download or export the deployment's SDL as `schema.graphql`, remove (or comment
out) `remote_schema_url`, and set this instead:

```toml
[tool.ariadne-codegen]
schema_path = "schema.graphql"
queries_path = "graphql"
# Keep the remaining existing options unchanged.
```

If both settings are present, Ariadne Codegen gives `schema_path` precedence.

## Run the example

Set either `DAGSTER_GRAPHQL_URL` to the complete endpoint URL or
`DAGSTER_BASE_URL` to the deployment root. For Dagster Cloud, also set
`DAGSTER_API_TOKEN`. Then run:

```console
uv run python demo_api.py
```

The example pages through every asset record, converts the paths to generated
`AssetKeyInput` models, fetches asset materialization and partition status, and
queries runs whose failed state was updated in the last 24 hours. GraphQL union
errors and successful results are handled with generated model types; application
code never parses response dictionaries.

## Classify asset partitions

`partition_classifier.py` divides every partition into exactly one of
`materialized`, `materializing`, `failed`, `skipped`, or `not-run`:

```python
from dagster_graphql_client import DagsterGraphQLClient
from demo_api import client_headers, graphql_url
from partition_classifier import classify_asset_partitions

with DagsterGraphQLClient(url=graphql_url(), headers=client_headers()) as client:
    categories = classify_asset_partitions(client, ["my_asset"])

print(categories.skipped)
print(categories.not_run)
for detail in categories.skipped_details:
    print(detail.partition, detail.reason, detail.metadata)
```

The classifier reads Dagster's native compressed status representation for
static, dynamic, time-window, and two-dimensional multipartitions. It then
batches and paginates historical-event requests only for missing partitions.
Native `FailedToMaterializeEvent` records marked `SKIPPED` are recognized, as
are observation events whose `status` text metadata begins with `Skipped`.

## Recent-activity dashboard

Run the NiceGUI dashboard with:

```console
uv run python -m query_app.frontend.nicegui_app
```

The dashboard defaults to the past 72 hours and can query 24-hour, 3-day,
7-day, or 30-day windows. It pages through runs updated during the selected
window and through each run's event connection, producing one latest-activity
row per asset partition. Asset definitions and their current partition keys are
loaded separately to establish the expected row set. Existing partitions with
no run or relevant event inside the selected window are classified as
`not-run`; recent activity is then overlaid and reconciled with Dagster's native
partition status. The dashboard does not scan historical events for every
partition at startup.
