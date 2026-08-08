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
