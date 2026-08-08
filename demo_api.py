import os

import requests


BASE_URL = os.environ["DAGSTER_BASE_URL"]
URL = f"{BASE_URL}/graphql?op=AssetRecordsQuery"


QUERY = """
query AssetRecordsQuery($cursor: String, $limit: Int) {
    assetRecordsOrError(cursor: $cursor, limit: $limit) {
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
"""


def get_asset_keys() -> list[list[str]]:
    cursor = None
    asset_keys = []

    while True:
        response = requests.post(
            URL,
            json={
                "operationName": "AssetRecordsQuery",
                "variables": {
                    "cursor": cursor,
                    "limit": 1000,
                },
                "query": QUERY,
            },
        )
        response.raise_for_status()

        result: dict = response.json()["data"]["assetRecordsOrError"]

        if result.get("__typename") == "PythonError":
            raise RuntimeError(result["message"])

        asset_keys.extend(
            asset["key"]["path"]
            for asset in result["assets"]
        )

        new_cursor = result["cursor"]
        if not new_cursor or new_cursor == cursor:
            break

        cursor = new_cursor

    return asset_keys


def main():
    asset_keys = get_asset_keys()
    print(f"{len(asset_keys)=}")
    if not asset_keys:
        return
    print(f"{len(asset_keys[0])}")

    print(asset_keys[0])


if __name__ == "__main__":
    main()
