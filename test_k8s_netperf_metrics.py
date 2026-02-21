#!/usr/bin/env python3
"""
Test k8s-netperf metrics query via remote orion_mcp server
Focus: Query metrics data directly, skip AI analysis
"""
import asyncio
import sys
import json
import os
sys.path.insert(0, '/Users/liqcui/goproject/github.com/liqcui/orion_mcp_client')

from orion_mcp_remote_client_npx import OrionMCPClient

async def test_k8s_netperf():
    print("=" * 80)
    print("k8s-netperf Metrics Query via Remote orion_mcp")
    print("=" * 80)

    # Remote orion_mcp server
    remote_url = "http://your-orion-mcp-server.example.com/mcp"
    print(f"Server: {remote_url}")
    print(f"Connection Method: npx mcp-remote (stdio bridge)")
    print()

    # Set proxy
    os.environ['https_proxy'] = 'http://proxy.example.com:3128'
    os.environ['http_proxy'] = 'http://proxy.example.com:3128'

    client = OrionMCPClient(remote_url)

    try:
        # Test 1: Get available configs (to find k8s-netperf configs)
        print("1. Getting available Orion configs...")
        try:
            configs = await client.get_orion_configs()
            print(f"   ✅ Got configs")

            # Filter for k8s-netperf related configs
            if isinstance(configs, list):
                netperf_configs = [c for c in configs if 'netperf' in c.lower() or 'network' in c.lower()]
                print(f"   Network/netperf configs found: {netperf_configs}")
            else:
                print(f"   Configs result: {configs}")
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()

        # Test 2: Get metrics for a network config
        print("\n2. Getting metrics for network performance config...")
        try:
            # Try common network config names
            config_to_try = "small-scale-udn-l3.yaml"  # Common network config

            metrics = await client.get_orion_metrics(config_to_try)
            print(f"   ✅ Got metrics for {config_to_try}")

            if isinstance(metrics, dict):
                for key, values in metrics.items():
                    print(f"   Config: {key}")
                    if isinstance(values, list):
                        print(f"   Total metrics: {len(values)}")
                        # Filter network-related metrics
                        network_metrics = [m for m in values if any(
                            net in m.lower() for net in ['network', 'tcp', 'udp', 'throughput', 'latency', 'bandwidth']
                        )]
                        print(f"   Network-related metrics: {len(network_metrics)}")
                        if network_metrics:
                            print(f"   Sample network metrics:")
                            for m in network_metrics[:5]:
                                print(f"      - {m}")
                    else:
                        print(f"   Values: {values}")
            else:
                print(f"   Result: {metrics}")
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()

        # Test 3: Query actual performance data for network metrics
        print("\n3. Querying network performance data from ES...")
        print("   (This queries actual metrics from Elasticsearch)")
        try:
            result = await client.openshift_report_on(
                versions="4.20",
                lookback="30",  # Last 30 days
                metric="99thEtcdDiskWalFsyncDurationSeconds",  # Network-related metric
                config="small-scale-udn-l3.yaml",
                options="json"
            )

            print(f"   ✅ Query successful!")
            print(f"   Result type: {type(result)}")

            if isinstance(result, str):
                try:
                    data = json.loads(result)
                    print(f"\n   📊 Data Summary:")
                    print(f"   Config: {data.get('config')}")
                    print(f"   Metric: {data.get('metric')}")
                    print(f"   Lookback: {data.get('lookback')} days")

                    if 'data' in data:
                        print(f"   Versions: {list(data['data'].keys())}")
                        for version, version_data in data['data'].items():
                            if isinstance(version_data, dict):
                                metric_key = data.get('metric')
                                if metric_key in version_data:
                                    metric_data = version_data[metric_key]
                                    if isinstance(metric_data, dict):
                                        values = metric_data.get('value', [])
                                        print(f"\n   Version {version}:")
                                        print(f"      Data points: {len(values) if isinstance(values, list) else 'N/A'}")
                                        if isinstance(values, list) and values:
                                            print(f"      Sample values: {values[:5]}")
                except json.JSONDecodeError:
                    print(f"   Raw result (first 500 chars):")
                    print(f"   {result[:500]}")
            else:
                print(f"   Result: {result}")

        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()
    
        print("\n" + "=" * 80)
        print("✅ k8s-netperf Metrics Test Complete!")
        print("=" * 80)
        print("\nNote: This test queries actual metrics data from Elasticsearch")
        print("via the remote orion_mcp server, without AI analysis.")

    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(test_k8s_netperf())
