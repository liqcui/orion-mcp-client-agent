#!/usr/bin/env python3
"""
UUID Metrics MCP CLI Client

A command-line interface for querying the UUID Metrics MCP server.
Provides interactive and script-friendly modes for searching performance metrics by UUID.
"""

import asyncio
import json
import sys
import argparse
from typing import Optional, List
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

class UUIDMCPClient:
    """CLI client for UUID Metrics MCP Server"""

    def __init__(self, server_script: str = "es_uuid_metrics_mcp_server.py"):
        self.server_script = server_script
        self.session: Optional[ClientSession] = None

    async def connect(self):
        """Connect to the MCP server"""
        import os
        # Create environment, fixing escaped characters in ES_SERVER
        env = os.environ.copy()
        if 'ES_SERVER' in env and '\\!' in env['ES_SERVER']:
            # Remove backslash escaping from bash history expansion
            env['ES_SERVER'] = env['ES_SERVER'].replace('\\!', '!')

        server_params = StdioServerParameters(
            command="python3",
            args=[self.server_script],
            env=env
        )

        self.client = stdio_client(server_params)
        self.streams = await self.client.__aenter__()
        read, write = self.streams

        self.session = ClientSession(read, write)
        await self.session.__aenter__()
        await self.session.initialize()

        print("✅ Connected to UUID Metrics MCP Server", file=sys.stderr)

    async def disconnect(self):
        """Disconnect from the MCP server"""
        if self.session:
            await self.session.__aexit__(None, None, None)
        if self.client:
            await self.client.__aexit__(None, None, None)

    async def list_tools(self):
        """List available tools"""
        tools = await self.session.list_tools()
        return [
            {
                "name": tool.name,
                "description": tool.description
            }
            for tool in tools.tools
        ]

    async def call_tool(self, tool_name: str, arguments: dict):
        """Call a tool and return the result"""
        result = await self.session.call_tool(tool_name, arguments)
        return json.loads(result.content[0].text)

    async def search_uuid(self, uuid: str, index_pattern: Optional[str] = None):
        """Search for a single UUID"""
        args = {"uuid": uuid}
        if index_pattern:
            args["index_pattern"] = index_pattern

        return await self.call_tool("search_by_uuid", args)

    async def search_multiple(self, uuids: List[str], index_pattern: Optional[str] = None):
        """Search for multiple UUIDs"""
        args = {"uuids": uuids}
        if index_pattern:
            args["index_pattern"] = index_pattern

        return await self.call_tool("search_multiple_uuids", args)

    async def get_metrics(self, uuid: str, metric_names: Optional[List[str]] = None, index_pattern: Optional[str] = None):
        """Get metrics for a UUID"""
        args = {"uuid": uuid}
        if metric_names:
            args["metric_names"] = metric_names
        if index_pattern:
            args["index_pattern"] = index_pattern

        return await self.call_tool("get_uuid_metrics", args)

    async def compare(self, uuids: List[str], index_pattern: Optional[str] = None):
        """Compare multiple UUIDs"""
        args = {"uuids": uuids}
        if index_pattern:
            args["index_pattern"] = index_pattern

        return await self.call_tool("compare_uuids", args)

    async def list_indices(self, filter_pattern: Optional[str] = None):
        """List available indices"""
        args = {}
        if filter_pattern:
            args["filter"] = filter_pattern

        return await self.call_tool("list_indices", args)


def print_json(data, pretty: bool = True):
    """Print JSON data"""
    if pretty:
        print(json.dumps(data, indent=2))
    else:
        print(json.dumps(data))


def print_table(data: dict, title: str):
    """Print data as a formatted table"""
    print(f"\n{'=' * 70}")
    print(f"{title}")
    print(f"{'=' * 70}")

    if "error" in data:
        print(f"❌ Error: {data['error']}")
        if "message" in data:
            print(f"   {data['message']}")
        return

    for key, value in data.items():
        if isinstance(value, (dict, list)):
            print(f"{key}: {json.dumps(value, indent=2)}")
        else:
            print(f"{key}: {value}")


def print_summary(result: dict, mode: str):
    """Print a summary of the result"""
    if mode == "search":
        if "error" in result:
            print(f"❌ {result['error']}")
        else:
            print(f"✅ Found {result.get('found', 0)} document(s) for UUID: {result.get('uuid')}")

    elif mode == "search_multiple":
        if "error" in result:
            print(f"❌ {result['error']}")
        else:
            print(f"✅ Found {result.get('found', 0)} / {result.get('requested', 0)} UUIDs")
            if result.get('missing'):
                print(f"❌ Missing: {', '.join(result['missing'])}")

    elif mode == "metrics":
        if "error" in result:
            print(f"❌ {result['error']}")
        else:
            print(f"✅ Retrieved {result.get('documents', 0)} metric document(s) for UUID: {result.get('uuid')}")

    elif mode == "compare":
        if "error" in result:
            print(f"❌ {result['error']}")
        else:
            print(f"✅ Compared {result.get('found_uuids', 0)} UUIDs")

    elif mode == "indices":
        if "error" in result:
            print(f"❌ {result['error']}")
        else:
            print(f"✅ Found {result.get('total', 0)} indices")


async def interactive_mode(client: UUIDMCPClient):
    """Run in interactive mode"""
    print("\n" + "=" * 70)
    print("UUID Metrics MCP Client - Interactive Mode")
    print("=" * 70)
    print("\nCommands:")
    print("  search <uuid>              - Search for a UUID")
    print("  multi <uuid1,uuid2,...>    - Search multiple UUIDs")
    print("  metrics <uuid>             - Get metrics for a UUID")
    print("  compare <uuid1,uuid2,...>  - Compare UUIDs")
    print("  indices [filter]           - List indices")
    print("  tools                      - List available tools")
    print("  help                       - Show this help")
    print("  exit                       - Exit")
    print()

    while True:
        try:
            command = input("uuid-mcp> ").strip()

            if not command:
                continue

            if command == "exit":
                break

            if command == "help":
                print("\nCommands:")
                print("  search <uuid>              - Search for a UUID")
                print("  multi <uuid1,uuid2,...>    - Search multiple UUIDs")
                print("  metrics <uuid>             - Get metrics for a UUID")
                print("  compare <uuid1,uuid2,...>  - Compare UUIDs")
                print("  indices [filter]           - List indices")
                print("  tools                      - List available tools")
                continue

            if command == "tools":
                tools = await client.list_tools()
                print("\nAvailable Tools:")
                for tool in tools:
                    print(f"  📦 {tool['name']}")
                    print(f"     {tool['description'][:80]}...")
                continue

            parts = command.split(maxsplit=1)
            cmd = parts[0]
            args = parts[1] if len(parts) > 1 else ""

            if cmd == "search":
                if not args:
                    print("❌ Usage: search <uuid>")
                    continue
                result = await client.search_uuid(args)
                print_json(result)
                print_summary(result, "search")

            elif cmd == "multi":
                if not args:
                    print("❌ Usage: multi <uuid1,uuid2,...>")
                    continue
                uuids = [u.strip() for u in args.split(",")]
                result = await client.search_multiple(uuids)
                print_json(result)
                print_summary(result, "search_multiple")

            elif cmd == "metrics":
                if not args:
                    print("❌ Usage: metrics <uuid>")
                    continue
                result = await client.get_metrics(args)
                print_json(result)
                print_summary(result, "metrics")

            elif cmd == "compare":
                if not args:
                    print("❌ Usage: compare <uuid1,uuid2,...>")
                    continue
                uuids = [u.strip() for u in args.split(",")]
                result = await client.compare(uuids)
                print_json(result)
                print_summary(result, "compare")

            elif cmd == "indices":
                result = await client.list_indices(args if args else None)
                print_json(result)
                print_summary(result, "indices")

            else:
                print(f"❌ Unknown command: {cmd}")
                print("Type 'help' for available commands")

        except KeyboardInterrupt:
            print("\n\nUse 'exit' to quit")
            continue
        except EOFError:
            break
        except Exception as e:
            print(f"❌ Error: {e}")

    print("\nGoodbye!")


async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="UUID Metrics MCP CLI Client",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Interactive mode
  %(prog)s

  # Search single UUID
  %(prog)s search 6ccd2597-7e9d-41b8-83d5-e2e79e51020a

  # Search multiple UUIDs
  %(prog)s multi uuid1,uuid2,uuid3

  # Get metrics
  %(prog)s metrics 6ccd2597-7e9d-41b8-83d5-e2e79e51020a

  # Compare UUIDs
  %(prog)s compare uuid1,uuid2

  # List indices
  %(prog)s indices

  # List indices with filter
  %(prog)s indices kube

  # Output as compact JSON
  %(prog)s search uuid1 --json

  # Use custom index pattern
  %(prog)s search uuid1 --index "ospst-*"
        """
    )

    parser.add_argument(
        "command",
        nargs="?",
        choices=["search", "multi", "metrics", "compare", "indices", "tools"],
        help="Command to execute (interactive mode if not specified)"
    )

    parser.add_argument(
        "args",
        nargs="*",
        help="Arguments for the command"
    )

    parser.add_argument(
        "--index",
        "-i",
        help="Index pattern to search"
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Output compact JSON (no pretty print)"
    )

    parser.add_argument(
        "--server",
        "-s",
        default="es_uuid_metrics_mcp_server.py",
        help="Path to MCP server script (default: es_uuid_metrics_mcp_server.py)"
    )

    args = parser.parse_args()

    # Create client
    client = UUIDMCPClient(args.server)

    try:
        # Connect to server
        await client.connect()

        # Interactive mode if no command specified
        if not args.command:
            await interactive_mode(client)
            return

        # Execute command
        result = None

        if args.command == "search":
            if not args.args:
                print("❌ Error: UUID required", file=sys.stderr)
                sys.exit(1)
            uuid = args.args[0]
            result = await client.search_uuid(uuid, args.index)
            print_summary(result, "search")

        elif args.command == "multi":
            if not args.args:
                print("❌ Error: UUIDs required (comma-separated)", file=sys.stderr)
                sys.exit(1)
            uuids = args.args[0].split(",")
            uuids = [u.strip() for u in uuids]
            result = await client.search_multiple(uuids, args.index)
            print_summary(result, "search_multiple")

        elif args.command == "metrics":
            if not args.args:
                print("❌ Error: UUID required", file=sys.stderr)
                sys.exit(1)
            uuid = args.args[0]
            metric_names = args.args[1].split(",") if len(args.args) > 1 else None
            if metric_names:
                metric_names = [m.strip() for m in metric_names]
            result = await client.get_metrics(uuid, metric_names, args.index)
            print_summary(result, "metrics")

        elif args.command == "compare":
            if not args.args:
                print("❌ Error: UUIDs required (comma-separated)", file=sys.stderr)
                sys.exit(1)
            uuids = args.args[0].split(",")
            uuids = [u.strip() for u in uuids]
            result = await client.compare(uuids, args.index)
            print_summary(result, "compare")

        elif args.command == "indices":
            filter_pattern = args.args[0] if args.args else None
            result = await client.list_indices(filter_pattern)
            print_summary(result, "indices")

        elif args.command == "tools":
            tools = await client.list_tools()
            print("\nAvailable Tools:")
            print("=" * 70)
            for tool in tools:
                print(f"\n📦 {tool['name']}")
                print(f"   {tool['description']}")
            result = {"tools": tools}

        # Print result
        if result:
            print()
            print_json(result, pretty=not args.json)

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)

    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
