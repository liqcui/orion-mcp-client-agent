#!/usr/bin/env python3
"""
Test to find what data is available on the remote orion_mcp server
Try multiple versions and configs to find working combinations
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, '/Users/liqcui/goproject/github.com/liqcui/orion_mcp_client')
from orion_mcp_remote_client_npx import OrionMCPClient


async def test_find_data():
    print("=" * 80)
    print("Finding Available Data on Remote orion_mcp Server")
    print("=" * 80)

    # Remote orion_mcp server
    remote_url = "http://your-orion-mcp-server.example.com/mcp"
    print(f"Server: {remote_url}\n")

    # Set proxy
    os.environ['https_proxy'] = 'http://proxy.example.com:3128'
    os.environ['http_proxy'] = 'http://proxy.example.com:3128'

    client = OrionMCPClient(remote_url)

    try:
        # Test 1: Get available configs
        print("1. Getting available configs...")
        configs = await client.get_orion_configs()
        print(f"   Available configs: {configs}\n")

        # Test 2: Try different versions
        versions_to_try = ["4.15", "4.16", "4.17", "4.18", "4.19", "4.20", "4.21"]
        metrics_to_try = [
            "podReadyLatency_P99",
            "etcdCPU_avg",
            "ovnCPU_avg",
            "99thEtcdDiskWalFsyncDurationSeconds"
        ]

        print("2. Testing different version/metric combinations...")
        print("   (Looking for actual data in Elasticsearch)\n")

        found_data = []

        for version in versions_to_try:
            for metric in metrics_to_try[:2]:  # Test first 2 metrics per version
                try:
                    print(f"   Trying: version={version}, metric={metric}...", end=" ")
                    result = await client.openshift_report_on(
                        versions=version,
                        lookback="60",  # Look back 60 days
                        metric=metric,
                        config="chaos_tests.yaml",
                        options="json"
                    )

                    # Check if we got actual data
                    if isinstance(result, str):
                        if "No data for version" not in result and "Error" not in result:
                            print("✅ HAS DATA!")
                            found_data.append({
                                "version": version,
                                "metric": metric,
                                "result_preview": result[:200]
                            })
                        else:
                            print(f"❌ {result[:80]}")
                    elif isinstance(result, dict):
                        if "error" not in result and result:
                            print("✅ HAS DATA!")
                            found_data.append({
                                "version": version,
                                "metric": metric,
                                "result": result
                            })
                        else:
                            print(f"❌ {result}")
                    else:
                        print(f"❌ Unexpected type: {type(result)}")

                except Exception as e:
                    print(f"❌ Error: {str(e)[:50]}")

                # Small delay to avoid overwhelming server
                await asyncio.sleep(0.5)

        # Summary
        print("\n" + "=" * 80)
        print("SUMMARY")
        print("=" * 80)

        if found_data:
            print(f"\n✅ Found {len(found_data)} version/metric combinations with data:\n")
            for item in found_data:
                print(f"   - Version: {item['version']}, Metric: {item['metric']}")
                if 'result' in item:
                    print(f"     Data: {json.dumps(item['result'], indent=6)[:200]}...")
                else:
                    print(f"     Preview: {item['result_preview']}...")
        else:
            print("\n❌ No data found for any tested combinations")
            print("   This could mean:")
            print("   - Remote server has different data than expected")
            print("   - Need to try different config files")
            print("   - Need to try different metrics")
            print("   - Elasticsearch may not have data for these versions")

        # Test 3: Try has_openshift_regressed (different approach)
        print("\n3. Testing has_openshift_regressed (regression detection)...")
        for version in ["4.18", "4.19"]:
            try:
                print(f"   Checking version {version}...", end=" ")
                result = await client.has_openshift_regressed(version, "60")
                print(f"\n   Result: {result[:200]}")
            except Exception as e:
                print(f"❌ Error: {e}")

    finally:
        await client.disconnect()

    print("\n" + "=" * 80)


if __name__ == "__main__":
    asyncio.run(test_find_data())
