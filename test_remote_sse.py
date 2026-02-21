#!/usr/bin/env python3
"""Test remote orion_mcp via SSE client"""
import asyncio
import os
from mcp import ClientSession
from mcp.client.sse import sse_client

async def test():
    print("=" * 80)
    print("Testing Remote orion_mcp via SSE")
    print("=" * 80)
    
    # Remote server URL
    url = "http://your-orion-mcp-server.example.com/mcp"
    print(f"URL: {url}\n")
    
    # Set proxy
    os.environ['https_proxy'] = 'http://proxy.example.com:3128'
    os.environ['http_proxy'] = 'http://proxy.example.com:3128'
    
    try:
        print("1. Connecting via SSE client...")
        async with sse_client(url) as (read, write):
            print("   ✅ SSE connection established!")
            
            print("\n2. Initializing MCP session...")
            async with ClientSession(read, write) as session:
                await session.initialize()
                print("   ✅ Session initialized!")
                
                # Test: List tools
                print("\n3. Listing tools...")
                result = await session.list_tools()
                print(f"   ✅ Found {len(result.tools)} tools:")
                for tool in result.tools:
                    print(f"      - {tool.name}")
                
                # Test: Call get_release_date
                print("\n4. Testing get_release_date...")
                res = await session.call_tool("get_release_date", {"version": "4.20"})
                if res.content:
                    print(f"   ✅ Result: {res.content[0].text}")
                
                # Test: Get configs
                print("\n5. Testing get_orion_configs...")
                res = await session.call_tool("get_orion_configs", {})
                if res.content:
                    import json
                    configs = json.loads(res.content[0].text)
                    print(f"   ✅ Got {len(configs)} configs")
                    print(f"   Sample: {configs[:3]}")
                
                print("\n" + "=" * 80)
                print("✅ Remote orion_mcp Connection Successful!")
                print("=" * 80)
                
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test())
