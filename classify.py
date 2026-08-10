"""Print raw Dagster partition classifications for one asset key."""

import argparse

from demo_api import client_headers, graphql_url
from partition_classifier import PartitionCategory, classify_asset_partitions
from query_app.dagster_client import create_dagster_client


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Classify every partition belonging to a Dagster asset."
    )
    parser.add_argument(
        "asset_key",
        nargs="+",
        help="Asset-key path components, for example: lo_l1b_goodtimes",
    )
    args = parser.parse_args()

    with create_dagster_client(
        url=graphql_url(), headers=client_headers()
    ) as client:
        categories = classify_asset_partitions(client, args.asset_key)

    print(f"asset: {' / '.join(categories.asset_key)}")
    for category in PartitionCategory:
        partitions = categories.for_category(category)
        print(f"\n{category.value} ({len(partitions)}):")
        for partition in partitions:
            print(partition)

    print("\nskipped details:")
    for detail in categories.skipped_details:
        print(
            detail.partition,
            f"run={detail.run_id}",
            f"reason={detail.reason}",
            f"metadata={dict(detail.metadata)}",
        )


if __name__ == "__main__":
    main()
