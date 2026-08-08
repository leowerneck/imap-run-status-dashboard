from dagster_graphql_client import DagsterGraphQLClient
from demo_api import client_headers, graphql_url
from partition_classifier import classify_asset_partitions


ASSET_KEY = "lo_l1b_goodtimes"


def main():
    with DagsterGraphQLClient(url=graphql_url(), headers=client_headers()) as client:
        categories = classify_asset_partitions(client, [ASSET_KEY])

    print("\n\nmaterialized:")
    print(categories.materialized)

    print("\n\nskipped:")
    print(categories.skipped)
    # print(categories.never_run)
    print("\n\nskipped details")
    for detail in categories.skipped_details:
        print(detail.partition, detail.reason, detail.metadata)


if __name__ == "__main__":
    main()
