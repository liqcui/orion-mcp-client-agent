#!/usr/bin/env python3
"""Test remote orion_mcp server connection"""
import asyncio
import sys
import os
sys.path.insert(0, '/Users/liqcui/goproject/github.com/liqcui/orion_mcp_client')

from orion_mcp_remote_client_npx import OrionMCPClient

async def test():
    print("=" * 80)
    print("Testing Remote orion_mcp Server via npx mcp-remote bridge")
    print("=" * 80)

    remote_url = "http://your-orion-mcp-server.example.com/mcp"
    print(f"Remote URL: {remote_url}")
    print(f"Connection Method: npx mcp-remote (stdio bridge)")
    print()

    # Set proxy
    os.environ['https_proxy'] = 'http://proxy.example.com:3128'
    os.environ['http_proxy'] = 'http://proxy.example.com:3128'

    client = OrionMCPClient(remote_url)

    try:
        # Test 1: List tools
        print("1. Listing available tools...")
        try:
            tools_result = await client.list_tools()
            print(f"   ✅ Found {len(tools_result)} tools:")
            for tool in tools_result[:5]:
                print(f"      - {tool['name']}")
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()
            return

        # Test 2: Get release date
        print("\n2. Testing get_release_date...")
        try:
            date = await client.get_release_date("4.20")
            print(f"   ✅ OCP 4.20 release date: {date}")
        except Exception as e:
            print(f"   ❌ Error: {e}")

        # Test 3: Get configs
        print("\n3. Testing get_orion_configs...")
        try:
            configs = await client.get_orion_configs()
            print(f"   ✅ Got configs (type: {type(configs)})")
            print(f"   Result: {configs}")
        except Exception as e:
            print(f"   ❌ Error: {e}")

        # Test 4: Performance analysis
        print("\n4. Testing openshift_report_on (with remote Orion)...")
        print("   This may take 30-60 seconds...")
        try:
            result = await client.openshift_report_on(
                versions="4.20",
                lookback="15",
                metric="podReadyLatency_P99",
                config="small-scale-udn-l3.yaml",
                options="json"
            )
            print(f"   ✅ Got result!")
            print(f"   Result type: {type(result)}")
            if isinstance(result, str):
                print(f"   Result (first 300 chars): {result[:300]}")
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()
    
        print("\n" + "=" * 80)
        print("✅ Remote orion_mcp Test Complete!")
        print("=" * 80)

    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(test())
