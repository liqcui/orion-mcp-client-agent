#!/usr/bin/env python3
"""
Test client for UUID Metrics MCP Server
"""

import asyncio
import json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def test_uuid_server():
    """Test the UUID Metrics MCP server"""

    import os

    # Create environment, fixing escaped characters in ES_SERVER
    env = os.environ.copy()
    if 'ES_SERVER' in env and '\\!' in env['ES_SERVER']:
        # Remove backslash escaping from bash history expansion
        env['ES_SERVER'] = env['ES_SERVER'].replace('\\!', '!')

    server_params = StdioServerParameters(
        command="python3",
        args=["es_uuid_metrics_mcp_server.py"],
        env=env
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # Initialize
            await session.initialize()

            # List available tools
            tools = await session.list_tools()
            print("=" * 70)
            print("Available Tools:")
            print("=" * 70)
            for tool in tools.tools:
                print(f"\n📦 {tool.name}")
                print(f"   {tool.description[:100]}...")
            print()

            # Test 1: List indices
            print("=" * 70)
            print("Test 1: List Indices")
            print("=" * 70)
            result = await session.call_tool("list_indices", {"filter": "kube"})
            print(result.content[0].text)
            print()

            # Test 2: Search by UUID
            print("=" * 70)
            print("Test 2: Search by UUID")
            print("=" * 70)
            test_uuid = "6ccd2597-7e9d-41b8-83d5-e2e79e51020a"
            result = await session.call_tool(
                "search_by_uuid",
                {"uuid": test_uuid}
            )
            response = json.loads(result.content[0].text)
            print(f"UUID: {test_uuid}")
            print(f"Found: {response.get('found', 0)} documents")
            if "error" in response:
                print(f"Error: {response['error']}")
            print()

            # Test 3: Search multiple UUIDs
            print("=" * 70)
            print("Test 3: Search Multiple UUIDs")
            print("=" * 70)
            test_uuids = [
                "6ccd2597-7e9d-41b8-83d5-e2e79e51020a",
                "95eb6eff-08de-4039-a797-977ac6e0c5a3",
                "25e4439e-a477-4086-b0aa-1f3b833e52e7"
            ]
            result = await session.call_tool(
                "search_multiple_uuids",
                {"uuids": test_uuids}
            )
            response = json.loads(result.content[0].text)
            print(f"Requested: {response.get('requested', 0)} UUIDs")
            print(f"Found: {response.get('found', 0)} UUIDs")
            print(f"Missing: {response.get('missing', [])}")
            print()

            print("=" * 70)
            print("✅ Tests Complete")
            print("=" * 70)

if __name__ == "__main__":
    asyncio.run(test_uuid_server())
