#!/usr/bin/env python3
"""
Test remote orion_mcp server connection using SSE client (NO npx required)
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

# Use SSE client - NO npx required!
from orion_mcp_remote_client_sse import OrionMCPClient


async def test():
    print("=" * 80)
    print("Testing Remote orion_mcp Server via SSE Client")
    print("(NO npx/Node.js required - Pure Python!)")
    print("=" * 80)

    remote_url = "http://your-orion-mcp-server.example.com/mcp"
    print(f"Remote URL: {remote_url}")
    print(f"Connection Method: Direct SSE (Python only)")
    print()

    # Set proxy if needed
    if os.getenv('https_proxy'):
        print(f"Using proxy: {os.getenv('https_proxy')}\n")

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

        # Test 2: Get configs
        print("\n2. Testing get_orion_configs...")
        try:
            configs = await client.get_orion_configs()
            print(f"   ✅ Got configs (type: {type(configs)})")
            print(f"   Result: {configs}")
        except Exception as e:
            print(f"   ❌ Error: {e}")

        # Test 3: Check for regressions
        print("\n3. Testing has_openshift_regressed...")
        print("   This may take 30-60 seconds...")
        try:
            result = await client.has_openshift_regressed("4.19", "60")
            print(f"   ✅ Got result!")
            print(f"   Result:\n{result}")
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
