#!/usr/bin/env python3
"""Test orion_mcp server data path"""
import asyncio
import sys
sys.path.insert(0, '/Users/liqcui/goproject/github.com/liqcui/orion_mcp_client')

from orion_mcp_remote_client_npx import OrionMCPClient

async def test():
    print("=" * 80)
    print("Testing orion_mcp Server Data Path")
    print("=" * 80)
    
    client = OrionMCPClient("http://localhost:3030")
    
    # Test 1: List tools
    print("\n1. Listing available tools...")
    try:
        tools_result = await client.list_tools()
        print(f"   ✅ Found {len(tools_result)} tools:")
        for tool in tools_result:
            print(f"      - {tool['name']}: {tool.get('description', 'No description')[:60]}")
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
        import traceback
        traceback.print_exc()
    
    # Test 3: Get configs
    print("\n3. Testing get_orion_configs...")
    try:
        configs = await client.get_orion_configs()
        print(f"   ✅ Found {len(configs)} configs:")
        for config in configs[:5]:
            print(f"      - {config}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    # Test 4: Get metrics for a config  
    print("\n4. Testing get_orion_metrics...")
    try:
        metrics = await client.get_orion_metrics("small-scale-udn-l3.yaml")
        print(f"   ✅ Got metrics!")
        if isinstance(metrics, dict):
            for key, values in metrics.items():
                print(f"      Config: {key}")
                if isinstance(values, list):
                    print(f"      Metrics: {len(values)} total")
                    print(f"      Sample: {values[:3]}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 80)
    print("✅ orion_mcp Basic Tests Complete!")
    print("=" * 80)

if __name__ == "__main__":
    asyncio.run(test())
