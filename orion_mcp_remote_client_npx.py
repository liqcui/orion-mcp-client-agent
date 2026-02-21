"""
MCP Client for Orion Performance Analysis Server

This client connects to the orion-mcp server and provides methods to call
all available tools for OpenShift performance regression analysis.

Supports both local (stdio) and remote (via npx mcp-remote bridge) connections.
"""

import asyncio
import json
import os
from typing import Any, Dict, List, Optional
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from contextlib import AsyncExitStack


class OrionMCPClient:
    """Client for interacting with the Orion MCP server via npx mcp-remote bridge."""

    def __init__(self, server_url: str = "http://localhost:3030"):
        """
        Initialize the Orion MCP client.

        Args:
            server_url: Full MCP endpoint URL (e.g., http://localhost:3030/mcp or remote URL)
        """
        self.server_url = server_url if server_url.endswith('/mcp') else f"{server_url}/mcp"
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()

    async def _ensure_connected(self):
        """Ensure MCP session is connected via npx mcp-remote bridge."""
        if self.session is not None:
            return

        # Use npx mcp-remote as a bridge to the remote HTTP server
        server_params = StdioServerParameters(
            command="npx",
            args=[
                "-y",
                "mcp-remote",
                self.server_url,
                "--allow-http"
            ],
            env={
                **os.environ,
                "https_proxy": "http://proxy.example.com:3128",
                "http_proxy": "http://proxy.example.com:3128",
            }
        )

        stdio_transport = await self.exit_stack.enter_async_context(
            stdio_client(server_params)
        )
        self.session = await self.exit_stack.enter_async_context(
            ClientSession(stdio_transport[0], stdio_transport[1])
        )

        await self.session.initialize()

    async def disconnect(self):
        """Disconnect from MCP server."""
        await self.exit_stack.aclose()
        self.session = None

    async def _call_tool(self, tool_name: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """
        Call a tool on the MCP server.

        Args:
            tool_name: Name of the tool to call
            params: Parameters to pass to the tool

        Returns:
            Parsed JSON response from the tool
        """
        await self._ensure_connected()

        # Call the tool
        result = await self.session.call_tool(tool_name, params or {})

        # Parse and return the result
        if not result.content:
            return {"error": "Empty response from tool", "tool": tool_name}

        if len(result.content) == 0:
            return {"error": "No content items in response", "tool": tool_name}

        content = result.content[0]

        # Handle text content (JSON)
        if hasattr(content, 'text'):
            content_text = content.text
            if not content_text or content_text.strip() == "":
                return {"error": "Empty text content from tool", "tool": tool_name}

            content_text = content_text.strip()

            try:
                # Try to parse as JSON
                if content_text[:1] in ['{', '[']:
                    return json.loads(content_text)
                else:
                    # Return plain text if not JSON
                    return content_text
            except json.JSONDecodeError as json_err:
                return {
                    "error": f"Malformed JSON response: {str(json_err)}",
                    "tool": tool_name,
                    "raw_content": content_text[:500],
                }

        # Handle image content
        elif hasattr(content, 'data'):
            return {
                "type": "image",
                "data": content.data,
                "mimeType": getattr(content, 'mimeType', 'image/jpeg')
            }

        return result

    async def get_release_date(self, version: str = "4.20") -> str:
        """
        Get the release date for a given OpenShift version.

        Args:
            version: OpenShift version (e.g., "4.20")

        Returns:
            Release date string or error message
        """
        return await self._call_tool("get_release_date", {"version": version})

    async def get_orion_configs(self) -> List[str]:
        """
        Get the list of available Orion configuration files.

        Returns:
            List of configuration filenames
        """
        return await self._call_tool("get_orion_configs")

    async def get_orion_metrics(self, config: str = "small-scale-udn-l3.yaml") -> Dict:
        """
        Get the list of metrics available for a specific Orion configuration.

        Args:
            config: Configuration filename (e.g., "small-scale-udn-l3.yaml")

        Returns:
            Dictionary with metrics for the configuration
        """
        return await self._call_tool("get_orion_metrics", {"config": config})

    async def openshift_report_on(
        self,
        versions: str = "4.19",
        lookback: str = "15",
        since: Optional[str] = None,
        metric: str = "podReadyLatency_P99",
        config: str = "small-scale-udn-l3.yaml",
        options: str = "image"
    ) -> Any:
        """
        Generate a performance analysis report for specified OpenShift versions.

        Args:
            versions: Comma-separated list of versions (e.g., "4.19,4.20")
            lookback: Number of days to look back (default: "15")
            since: Optional date to begin lookback
            metric: Metric to analyze (default: "podReadyLatency_P99")
            config: Configuration file to use (default: "small-scale-udn-l3.yaml")
            options: Output format: "image", "json", "both", or "json:ocpVirtVersion"

        Returns:
            Image data (base64) or JSON data depending on options
        """
        params = {
            "versions": versions,
            "lookback": lookback,
            "metric": metric,
            "config": config,
            "options": options
        }
        if since:
            params["since"] = since

        return await self._call_tool("openshift_report_on", params)

    async def openshift_report_on_pr(
        self,
        version: str = "4.20",
        lookback: str = "15",
        organization: str = "openshift",
        repository: str = "ovn-kubernetes",
        pull_request: str = "2841"
    ) -> Dict:
        """
        Analyze performance impact of a specific Pull Request.

        Args:
            version: OpenShift version (default: "4.20")
            lookback: Number of days to look back (default: "15")
            organization: GitHub organization (default: "openshift")
            repository: GitHub repository (default: "ovn-kubernetes")
            pull_request: PR number (default: "2841")

        Returns:
            Dictionary with PR performance analysis
        """
        return await self._call_tool("openshift_report_on_pr", {
            "version": version,
            "lookback": lookback,
            "organization": organization,
            "repository": repository,
            "pull_request": pull_request
        })

    async def has_openshift_regressed(
        self,
        version: str = "4.19",
        lookback: str = "15"
    ) -> str:
        """
        Check if OpenShift has performance regressions.

        Args:
            version: OpenShift version to check (default: "4.19")
            lookback: Number of days to look back (default: "15")

        Returns:
            String describing any regressions found or "No regressions found"
        """
        return await self._call_tool("has_openshift_regressed", {
            "version": version,
            "lookback": lookback
        })

    async def has_networking_regressed(
        self,
        version: str = "4.19",
        lookback: str = "15"
    ) -> str:
        """
        Check if networking-specific performance has regressed.

        Args:
            version: OpenShift version to check (default: "4.19")
            lookback: Number of days to look back (default: "15")

        Returns:
            String describing any regressions found or "No regressions found"
        """
        return await self._call_tool("has_networking_regressed", {
            "version": version,
            "lookback": lookback
        })

    async def metrics_correlation(
        self,
        metric1: str = "podReadyLatency_P99",
        metric2: str = "ovnCPU_avg",
        config: str = "trt-external-payload-cluster-density.yaml",
        since: Optional[str] = None,
        version: str = "4.19",
        lookback: str = "15"
    ) -> Any:
        """
        Calculate and visualize correlation between two metrics.

        Args:
            metric1: First metric to analyze
            metric2: Second metric to analyze
            config: Configuration file to use
            since: Optional date to begin lookback
            version: OpenShift version (default: "4.19")
            lookback: Number of days to look back (default: "15")

        Returns:
            Image data (base64) showing scatter plot with correlation
        """
        params = {
            "metric1": metric1,
            "metric2": metric2,
            "config": config,
            "version": version,
            "lookback": lookback
        }
        if since:
            params["since"] = since

        return await self._call_tool("metrics_correlation", params)

    async def has_nightly_regressed(
        self,
        nightly_version: str,
        previous_nightly: str = "",
        lookback: str = "30",
        configs: str = ""
    ) -> str:
        """
        Detect regressions for a specific OpenShift nightly version.

        Args:
            nightly_version: Full nightly version string (e.g., "4.22.0-0.nightly-2026-01-05-203335")
            previous_nightly: Optional previous nightly to compare against
            lookback: Number of days to look back (default: "30")
            configs: Comma-separated list of config files (optional)

        Returns:
            String with regression details or "No regressions found"
        """
        return await self._call_tool("has_nightly_regressed", {
            "nightly_version": nightly_version,
            "previous_nightly": previous_nightly,
            "lookback": lookback,
            "configs": configs
        })

    async def list_tools(self) -> List[Dict]:
        """
        List all available tools on the server.

        Returns:
            List of tool definitions
        """
        await self._ensure_connected()

        tools = await self.session.list_tools()
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "inputSchema": tool.inputSchema
            }
            for tool in tools.tools
        ]

    async def list_resources(self) -> List[Dict]:
        """
        List all available resources on the server.

        Returns:
            List of resource definitions
        """
        await self._ensure_connected()

        resources = await self.session.list_resources()
        return [
            {
                "uri": resource.uri,
                "name": resource.name,
                "description": resource.description
            }
            for resource in resources.resources
        ]


# Example usage
async def main():
    """Example usage of the Orion MCP Client."""

    # Initialize client - use remote URL from .env or default to local
    remote_url = os.getenv("MCP_SERVER_URL", "http://localhost:3030/mcp")
    client = OrionMCPClient(remote_url)

    print("=== Orion MCP Client Example ===")
    print(f"Server: {remote_url}\n")

    try:
        # Example 1: List available tools
        print("1. Listing available tools...")
        tools = await client.list_tools()
        print(f"   Found {len(tools)} tools:")
        for tool in tools:
            print(f"   - {tool['name']}")
        print()

        # Example 2: Get release date
        print("2. Getting release date for OCP 4.20...")
        release_date = await client.get_release_date("4.20")
        print(f"   Release date: {release_date}\n")

        # Example 3: Get available configs
        print("3. Getting available Orion configs...")
        configs = await client.get_orion_configs()
        print(f"   Configs (type: {type(configs)}): {configs}\n")

        # Example 4: Get metrics for a config
        print("4. Getting metrics for small-scale-udn-l3.yaml...")
        metrics = await client.get_orion_metrics("small-scale-udn-l3.yaml")
        print(f"   Metrics preview: {str(metrics)[:200]}...\n")

        # Example 5: Check for regressions
        print("5. Checking for OpenShift regressions in version 4.20...")
        regressions = await client.has_openshift_regressed("4.20", "15")
        print(f"   Result: {regressions}\n")

    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
