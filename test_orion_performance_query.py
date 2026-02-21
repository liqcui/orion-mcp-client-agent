#!/usr/bin/env python3
"""Test orion_mcp performance query that accesses ES"""
import asyncio
import sys
import json
sys.path.insert(0, '/Users/liqcui/goproject/github.com/liqcui/orion_mcp_client')

from orion_mcp_remote_client_npx import OrionMCPClient

async def test():
    print("=" * 80)
    print("Testing orion_mcp Performance Analysis (ES Data Path)")
    print("=" * 80)
    
    client = OrionMCPClient("http://localhost:3030")
    
    print("\n⏳ Running performance analysis...")
    print("   This queries Elasticsearch for actual metrics data")
    print("   May take 30-60 seconds...\n")
    
    try:
        # This should query ES via Orion CLI
        result = await client.openshift_report_on(
            versions="4.20",
            lookback="15",
            metric="podReadyLatency_P99",
            config="small-scale-udn-l3.yaml",
            options="json"
        )
        
        print("✅ Performance analysis complete!")
        print(f"Result type: {type(result)}")
        print(f"Result: {result}")
        
        # Try to parse if it's text
        if hasattr(result, 'text'):
            print("\n📊 Analysis Results:")
            try:
                data = json.loads(result.text)
                print(json.dumps(data, indent=2)[:500])
            except:
                print(result.text[:500])
        elif isinstance(result, dict):
            print("\n📊 Analysis Results:")
            print(json.dumps(result, indent=2)[:500])
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 80)

if __name__ == "__main__":
    asyncio.run(test())
