#!/usr/bin/env python3
import asyncio
import sys
sys.path.insert(0, '/Users/liqcui/goproject/github.com/liqcui/orion_mcp_client')
from orion_mcp_remote_client_npx import OrionMCPClient

async def test():
    print("=" * 80)
    print("Testing orion_mcp - Simple Queries")
    print("=" * 80)
    
    client = OrionMCPClient("http://localhost:3030")
    
    # Test 1: Has regressed (this queries ES)
    print("\n1. Testing has_openshift_regressed (queries ES)...")
    try:
        result = await client.has_openshift_regressed(
            version="4.20",
            lookback="15"
        )
        print(f"   ✅ Result: {result[:200] if len(result) > 200 else result}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test 2: Check resources
    print("\n2. Checking data source...")
    try:
        resources = await client.list_resources()
        print(f"   ✅ Found {len(resources)} resources")
        for res in resources:
            print(f"      - {res.uri}")
            if 'data_source' in res.uri:
                # Try to read it
                try:
                    content = await client.session.read_resource(res.uri)
                    print(f"        Data source: {content.contents[0].text if content.contents else 'N/A'}")
                except:
                    pass
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n" + "=" * 80)

if __name__ == "__main__":
    asyncio.run(test())
