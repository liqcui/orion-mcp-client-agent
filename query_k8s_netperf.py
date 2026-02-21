#!/usr/bin/env python3
"""
Query k8s-netperf metrics from remote orion_mcp server
Focus: Direct metrics query without AI analysis
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, '/Users/liqcui/goproject/github.com/liqcui/orion_mcp_client')
from orion_mcp_remote_client_npx import OrionMCPClient


async def query_k8s_netperf(version="4.19", lookback="30", metric="podReadyLatency_P99"):
    """Query k8s-netperf metrics from remote orion_mcp server"""

    print("=" * 80)
    print("k8s-netperf Metrics Query")
    print("=" * 80)

    # Remote orion_mcp server
    remote_url = "http://your-orion-mcp-server.example.com/mcp"
    print(f"Server: {remote_url}")
    print(f"Version: {version}")
    print(f"Lookback: {lookback} days")
    print(f"Metric: {metric}")
    print()

    # Set proxy
    os.environ['https_proxy'] = 'http://proxy.example.com:3128'
    os.environ['http_proxy'] = 'http://proxy.example.com:3128'

    client = OrionMCPClient(remote_url)

    try:
        print("Connecting to remote orion_mcp server...")

        # Get available configs
        configs = await client.get_orion_configs()
        print(f"✅ Available configs: {configs}\n")

        # Query metrics from Elasticsearch
        print(f"Querying {metric} for version {version}...")
        result = await client.openshift_report_on(
            versions=version,
            lookback=lookback,
            metric=metric,
            config="chaos_tests.yaml",  # Use available config
            options="json"
        )

        print("✅ Query complete!\n")

        # Parse and display results
        if isinstance(result, str):
            try:
                data = json.loads(result)
                print("📊 Results:")
                print(json.dumps(data, indent=2))
            except json.JSONDecodeError:
                print(f"Raw result: {result}")
        elif isinstance(result, dict):
            print("📊 Results:")
            print(json.dumps(result, indent=2))
        else:
            print(f"Result: {result}")

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

    finally:
        await client.disconnect()

    print("\n" + "=" * 80)


if __name__ == "__main__":
    # Parse command line arguments
    import argparse

    parser = argparse.ArgumentParser(description="Query k8s-netperf metrics from orion_mcp")
    parser.add_argument("--version", default="4.19", help="OpenShift version (default: 4.19)")
    parser.add_argument("--lookback", default="30", help="Days to look back (default: 30)")
    parser.add_argument("--metric", default="podReadyLatency_P99", help="Metric to query")

    args = parser.parse_args()

    asyncio.run(query_k8s_netperf(args.version, args.lookback, args.metric))
