#!/usr/bin/env python3
"""
Orion MCP Client with FastAPI and LangGraph Integration
Provides AI-powered chat interface for interacting with Orion performance analysis MCP tools
"""

import asyncio
import json
import logging
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, AsyncGenerator
import traceback
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from pydantic import BaseModel, Field, ConfigDict

# MCP and LangGraph imports
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

# LangChain and LangGraph imports
from langchain.tools import BaseTool
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from dotenv import load_dotenv

# Custom tools for field mapping (inline implementation)
import requests
from requests.packages.urllib3.exceptions import InsecureRequestWarning
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)

class OrionCustomClient:
    """
    Custom Orion client that handles field name differences

    Your OpenSearch uses: ocpVersion, benchmark
    This class provides automatic translation to correct field names.
    """

    def __init__(self, es_server: str):
        self.es_server = es_server
        # Search multiple index patterns: perf_scale_ci, ripsaw-kube-burner, and ospst-ripsaw-kube-burner
        self.index_pattern = "perf_scale_ci-*,ripsaw-kube-burner-*,ospst-ripsaw-kube-burner*"

        # Field mapping: what we call it -> what OpenSearch has
        self.field_map = {
            "version": "ocpVersion.keyword",
            "benchmark": "benchmark.keyword"
        }

    def query_es(self, query: dict) -> dict:
        """Execute OpenSearch query"""
        # Parse credentials from URL if present and construct clean URL
        auth = None
        clean_server_url = self.es_server

        if "@" in self.es_server:
            import re
            # Extract credentials and clean URL
            match = re.search(r'(https?://)([^:]+):([^@]+)@(.+)', self.es_server)
            if match:
                protocol = match.group(1)
                username = match.group(2)
                password = match.group(3)
                host = match.group(4)
                auth = (username, password)
                clean_server_url = f"{protocol}{host}"

        url = f"{clean_server_url}/{self.index_pattern}/_search"

        try:
            response = requests.post(
                url,
                json=query,
                verify=False,
                auth=auth,
                timeout=30
            )

            if response.status_code == 200:
                return response.json()
            else:
                return {"error": f"ES query failed: {response.status_code}"}
        except Exception as e:
            return {"error": f"ES connection error: {str(e)}"}

    def get_versions_with_data(self, lookback_days: int = 30) -> List[str]:
        """Get list of OpenShift versions that have data"""

        query = {
            "size": 0,
            "query": {
                "range": {
                    "timestamp": {
                        "gte": f"now-{lookback_days}d"
                    }
                }
            },
            "aggs": {
                "versions": {
                    "terms": {
                        "field": self.field_map["version"],
                        "size": 100
                    }
                }
            }
        }

        result = self.query_es(query)

        if "error" in result:
            return []

        buckets = result.get("aggregations", {}).get("versions", {}).get("buckets", [])
        return [b["key"] for b in buckets]

    def get_configurations_with_data(self, lookback_days: int = 30) -> List[str]:
        """Get list of configurations/benchmarks that have data"""

        query = {
            "size": 0,
            "query": {
                "range": {
                    "timestamp": {
                        "gte": f"now-{lookback_days}d"
                    }
                }
            },
            "aggs": {
                "configs": {
                    "terms": {
                        "field": self.field_map["benchmark"],
                        "size": 100
                    }
                }
            }
        }

        result = self.query_es(query)

        if "error" in result:
            return []

        buckets = result.get("aggregations", {}).get("configs", {}).get("buckets", [])
        return [b["key"] for b in buckets]

    def get_performance_data(
        self,
        version: str,
        benchmark: str,
        lookback_days: int = 30
    ) -> Dict[str, Any]:
        """
        Get performance data for a specific version and benchmark

        This uses correct field mapping (ocpVersion instead of version)
        """

        query = {
            "size": 100,
            "query": {
                "bool": {
                    "must": [
                        {"term": {self.field_map["version"]: version}},
                        {"term": {self.field_map["benchmark"]: benchmark}},
                        {"range": {"timestamp": {"gte": f"now-{lookback_days}d"}}}
                    ]
                }
            },
            "sort": [{"timestamp": {"order": "desc"}}]
        }

        result = self.query_es(query)

        if "error" in result:
            return {"error": result["error"]}

        hits = result.get("hits", {}).get("hits", [])

        if not hits:
            return {
                "error": f"No data found for version {version} and benchmark {benchmark}",
                "suggestion": "Try one of the available versions or benchmarks"
            }

        # Extract and format results
        data = []
        for hit in hits:
            source = hit["_source"]
            data.append({
                "uuid": source.get("uuid"),
                "timestamp": source.get("timestamp"),
                "benchmark": source.get("benchmark"),
                "ocpVersion": source.get("ocpVersion"),
                "clusterType": source.get("clusterType"),
                "networkType": source.get("networkType"),
                "jobStatus": source.get("jobStatus"),
                "buildUrl": source.get("buildUrl"),
                "executionDate": source.get("executionDate")
            })

        return {
            "version": version,
            "benchmark": benchmark,
            "data_points": len(data),
            "date_range": {
                "from": data[-1]["timestamp"] if data else None,
                "to": data[0]["timestamp"] if data else None
            },
            "results": data
        }

    def get_test_runs_by_uuids(self, uuids: List[str]) -> List[Dict[str, Any]]:
        """
        Get test run details by UUID(s)

        Args:
            uuids: List of test run UUIDs to search for

        Returns:
            List of test run details with version, benchmark, and all metadata
        """
        if not uuids:
            return []

        # Try with uuid.keyword first, then fallback to uuid if needed
        # Use bool query with should to match any UUID
        query = {
            "size": 100,  # Increased to ensure we get all matches
            "query": {
                "bool": {
                    "should": [
                        {"terms": {"uuid.keyword": uuids}},
                        {"terms": {"uuid": uuids}}
                    ],
                    "minimum_should_match": 1
                }
            },
            "sort": [
                {"timestamp": {"order": "desc"}}
            ]
        }

        result = self.query_es(query)

        if "error" in result:
            return [{"error": result["error"], "uuids_searched": uuids}]

        hits = result.get("hits", {}).get("hits", [])

        if not hits:
            # Try a simpler query to see if UUIDs exist at all
            sample_query = {
                "size": 5,
                "query": {"match_all": {}},
                "_source": ["uuid", "ocpVersion", "benchmark", "timestamp"]
            }
            sample_result = self.query_es(sample_query)
            sample_hits = sample_result.get("hits", {}).get("hits", [])

            sample_uuids = []
            if sample_hits:
                sample_uuids = [h["_source"].get("uuid") for h in sample_hits[:3]]

            return [{
                "error": "No test runs found",
                "uuids_searched": uuids,
                "note": "UUIDs may not exist or may be older than index retention period",
                "debug_info": {
                    "searched_uuids": uuids,
                    "sample_uuids_from_database": sample_uuids,
                    "suggestion": "Use UUIDs from get_performance_data() results or check that UUIDs are valid"
                }
            }]

        # Extract full test run details
        results = []
        for hit in hits:
            source = hit["_source"]
            results.append({
                "uuid": source.get("uuid"),
                "ocpVersion": source.get("ocpVersion"),
                "benchmark": source.get("benchmark"),
                "timestamp": source.get("timestamp"),
                "clusterType": source.get("clusterType"),
                "networkType": source.get("networkType"),
                "jobStatus": source.get("jobStatus"),
                "buildUrl": source.get("buildUrl"),
                "executionDate": source.get("executionDate"),
                "metrics": source.get("metrics", {}),  # Include all metrics
            })

        return results

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Suppress warnings
import warnings
warnings.filterwarnings("ignore", category=UserWarning, module="pydantic")

class _SuppressInvalidHttp(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        return "Invalid HTTP request received" not in msg

logging.getLogger("uvicorn").addFilter(_SuppressInvalidHttp())
logging.getLogger("uvicorn.error").addFilter(_SuppressInvalidHttp())
logging.getLogger("uvicorn.access").addFilter(_SuppressInvalidHttp())
logging.getLogger("uvicorn.protocols.http.h11_impl").addFilter(_SuppressInvalidHttp())
logging.getLogger("uvicorn.protocols.http.httptools_impl").addFilter(_SuppressInvalidHttp())

def mask_credentials(url: str) -> str:
    """Mask credentials in URLs for safe logging"""
    if not url or "@" not in url:
        return url

    import re
    # Match pattern: protocol://user:password@host
    pattern = r'(https?://)([^:]+):([^@]+)@(.+)'
    match = re.match(pattern, url)

    if match:
        protocol, user, password, host = match.groups()
        return f"{protocol}{user}:***@{host}"

    return url

class ChatRequest(BaseModel):
    message: str = Field(..., description="User message to process")
    conversation_id: str = Field(default="default", description="Conversation identifier")
    system_prompt: Optional[str] = Field(default=None, description="Optional system prompt override")

class SystemPromptRequest(BaseModel):
    system_prompt: str = Field(..., description="System prompt to set")
    conversation_id: str = Field(default="default", description="Conversation identifier")

class HealthResponse(BaseModel):
    status: str = Field(..., description="Health status")
    timestamp: str = Field(..., description="Check timestamp")
    details: Dict[str, Any] = Field(default_factory=dict, description="Additional details")

class MCPTool(BaseTool):
    """LangChain tool wrapper for MCP tools"""

    name: str
    description: str
    mcp_client: 'MCPClient'

    def __init__(self, name: str, description: str, mcp_client: 'MCPClient'):
        super().__init__(name=name, description=description, mcp_client=mcp_client)

    def _run(self, **kwargs) -> str:
        raise NotImplementedError("Use async version")

    async def _arun(self, **kwargs) -> str:
        try:
            # Handle both direct kwargs and nested kwargs
            params = kwargs.get('kwargs', kwargs) or {}
            if isinstance(params, dict):
                # Remove None values to use tool defaults
                params = {k: v for k, v in params.items() if v is not None}

            # Don't wrap here - call_tool() will handle wrapping in 'request' key
            result = await self.mcp_client.call_tool(self.name, params)
            return json.dumps(result, indent=2)
        except Exception as e:
            logger.error(f"Error calling MCP tool {self.name}: {e}")
            return f"Error: {str(e)}"


class CustomOrionTool(BaseTool):
    """LangChain tool wrapper for custom Orion tools with field mapping"""

    name: str
    description: str
    custom_client: Any  # OrionCustomClient
    tool_function: Any  # callable

    model_config = ConfigDict(arbitrary_types_allowed=True)

    def __init__(self, name: str, description: str, custom_client: OrionCustomClient, tool_function: callable):
        super().__init__(
            name=name,
            description=description,
            custom_client=custom_client,
            tool_function=tool_function
        )

    def _run(self, **kwargs) -> str:
        raise NotImplementedError("Use async version")

    async def _arun(self, **kwargs) -> str:
        try:
            # Handle both direct kwargs and nested kwargs (remove 'kwargs' wrapper if present)
            params = kwargs.get('kwargs', kwargs) or {}
            if isinstance(params, dict):
                # Remove None values and the 'kwargs' key itself to use defaults
                params = {k: v for k, v in params.items() if v is not None and k != 'kwargs'}

            result = self.tool_function(**params)
            return result if isinstance(result, str) else json.dumps(result, indent=2)
        except Exception as e:
            logger.error(f"Error calling custom tool {self.name}: {e}")
            logger.error(f"Received kwargs: {kwargs}")
            return f"Error: {str(e)}"

class MCPClient:
    """MCP Client for interacting with the Orion MCP server"""

    def __init__(self, mcp_server_url: str = "http://localhost:3030", es_server: str = None):
        self.mcp_server_url = mcp_server_url
        self.es_server = es_server or os.getenv('ES_SERVER')
        self.session = None
        self.available_tools: List[Dict[str, Any]] = []
        self.langchain_tools: List[MCPTool] = []
        self.custom_client: Optional[OrionCustomClient] = None

        # Initialize custom client if ES_SERVER is available
        if self.es_server:
            try:
                self.custom_client = OrionCustomClient(self.es_server)
                logger.info(f"Initialized custom Orion client with ES_SERVER: {mask_credentials(self.es_server)}")
            except Exception as e:
                logger.warning(f"Failed to initialize custom Orion client: {e}")

    async def connect(self):
        try:
            url = f"{self.mcp_server_url}/mcp"
            async with streamablehttp_client(url) as (read_stream, write_stream, get_session_id):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    session_id = get_session_id()
                    logger.info(f"Session ID: {session_id}")
                    tools_result = await session.list_tools()
                    logger.info(f"Discovered {len(tools_result.tools)} MCP tools")

                    # Rebuild tool list idempotently to avoid duplicate growth across reconnects
                    new_available_tools: List[Dict[str, Any]] = []
                    seen_tool_names = set()

                    for tool in tools_result.tools:
                        name = getattr(tool, "name", None)
                        if not name or name in seen_tool_names:
                            continue
                        seen_tool_names.add(name)

                        logger.info(f"Tool discovered: {name}")
                        input_schema = {}
                        try:
                            if tool.inputSchema:
                                if isinstance(tool.inputSchema, dict):
                                    input_schema = tool.inputSchema
                                elif hasattr(tool.inputSchema, "model_dump"):
                                    input_schema = tool.inputSchema.model_dump()
                                elif hasattr(tool.inputSchema, "dict"):
                                    input_schema = tool.inputSchema.dict()
                        except Exception:
                            input_schema = {}

                        new_available_tools.append({
                            "name": name,
                            "description": getattr(tool, "description", ""),
                            "input_schema": input_schema
                        })

                    # Replace existing tools rather than appending to prevent growth
                    self.available_tools = new_available_tools
                    self._create_langchain_tools()
                    logger.info(f"Loaded {len(self.available_tools)} MCP tools + {len(self._get_custom_tools())} custom tools")
            return True

        except Exception as e:
            traceback.print_exc()
            logger.error(f"Failed to connect to MCP server: {e}")
            # Even if MCP server connection fails, we can still use custom tools
            if self.custom_client:
                logger.info("Using custom tools only (MCP server unavailable)")
                self.available_tools = []
                self._create_langchain_tools()
                return True
            return False

    def _get_custom_tools(self) -> List[CustomOrionTool]:
        """Create custom tools with field mapping if custom client is available"""
        if not self.custom_client:
            return []

        custom_tools = []

        # Tool 1: Get available versions
        def get_versions_wrapper(lookback_days: int = 30) -> str:
            versions = self.custom_client.get_versions_with_data(lookback_days)
            if not versions:
                return f"No versions found in the last {lookback_days} days."
            result = f"Available OpenShift versions (last {lookback_days} days):\n"
            for v in versions:
                result += f"  - {v}\n"
            return result

        custom_tools.append(CustomOrionTool(
            name="get_available_versions",
            description=(
                "[PRIMARY TOOL - USE THIS FIRST] Get list of available OpenShift versions from performance data. "
                "This tool queries OpenSearch DIRECTLY with correct field mapping (ocpVersion.keyword). "
                "ALWAYS call this BEFORE querying specific performance data to get exact version strings. "
                "Returns full nightly version strings like '4.22.0-0.nightly-2026-02-08-124411'. "
                "Args: lookback_days (int, default=30) - Number of days to look back. "
                "This tool ALWAYS works even if other MCP tools fail."
            ),
            custom_client=self.custom_client,
            tool_function=get_versions_wrapper
        ))

        # Tool 2: Get available benchmarks
        def get_benchmarks_wrapper(lookback_days: int = 30) -> str:
            benchmarks = self.custom_client.get_configurations_with_data(lookback_days)
            if not benchmarks:
                return f"No benchmarks found in the last {lookback_days} days."
            result = f"Available benchmarks/configurations (last {lookback_days} days):\n"
            for b in benchmarks:
                result += f"  - {b}\n"
            return result

        custom_tools.append(CustomOrionTool(
            name="get_available_benchmarks",
            description=(
                "[PRIMARY TOOL - USE THIS FIRST] Get list of available benchmark/configuration names from performance data. "
                "This tool queries OpenSearch DIRECTLY with correct field mapping (benchmark.keyword). "
                "ALWAYS call this to discover what benchmarks are available before querying specific data. "
                "Returns benchmark names like 'cluster-density-v2', 'workers-scale', 'node-density-heavy'. "
                "Args: lookback_days (int, default=30) - Number of days to look back. "
                "This tool ALWAYS works even if other MCP tools fail."
            ),
            custom_client=self.custom_client,
            tool_function=get_benchmarks_wrapper
        ))

        # Tool 3: Get performance data
        def get_performance_wrapper(version: str, benchmark: str, lookback_days: int = 30) -> str:
            data = self.custom_client.get_performance_data(version, benchmark, lookback_days)

            if "error" in data:
                error_msg = data["error"]
                suggestion = data.get("suggestion", "")
                result = f"Error: {error_msg}\n"
                if suggestion:
                    result += f"\n{suggestion}\n"
                result += "\nTip: Use get_available_versions() and get_available_benchmarks() to see what data is available."
                return result

            return json.dumps(data, indent=2)

        custom_tools.append(CustomOrionTool(
            name="get_performance_data",
            description=(
                "[PRIMARY TOOL - USE THIS FOR DATA] Get detailed performance data for a specific OpenShift version and benchmark. "
                "This tool queries OpenSearch DIRECTLY with correct field mapping (ocpVersion.keyword, benchmark.keyword). "
                "REQUIRED: Call get_available_versions() and get_available_benchmarks() FIRST to get valid values. "
                "Args: "
                "  version (str, required) - EXACT version string from get_available_versions() (e.g., '4.22.0-0.nightly-2026-02-08-124411'), "
                "  benchmark (str, required) - Exact benchmark name from get_available_benchmarks() (e.g., 'cluster-density-v2'), "
                "  lookback_days (int, default=30) - Number of days to look back. "
                "Returns: JSON with performance data including test runs, timestamps, cluster info, job status, and build URLs. "
                "This tool ALWAYS works even if other MCP tools fail."
            ),
            custom_client=self.custom_client,
            tool_function=get_performance_wrapper
        ))

        # Tool 4: Get test runs by UUIDs
        def get_by_uuids_wrapper(uuids: str) -> str:
            """
            Get test run details by UUID(s).
            Args:
                uuids: Comma-separated list of UUIDs (e.g., "uuid1,uuid2,uuid3")
            """
            # Parse comma-separated UUIDs
            uuid_list = [u.strip() for u in uuids.split(",") if u.strip()]

            if not uuid_list:
                return "Error: No UUIDs provided. Please provide comma-separated UUIDs."

            results = self.custom_client.get_test_runs_by_uuids(uuid_list)

            if not results:
                return f"No test runs found for UUIDs: {uuids}"

            # Check for errors
            if results and "error" in results[0]:
                return json.dumps(results[0], indent=2)

            # Format results with version grouping
            version_groups = {}
            for result in results:
                version = result.get("ocpVersion", "unknown")
                if version not in version_groups:
                    version_groups[version] = []
                version_groups[version].append(result)

            output = f"Found {len(results)} test run(s) for {len(uuid_list)} UUID(s):\n\n"

            for version, runs in version_groups.items():
                output += f"Version: {version}\n"
                output += f"Benchmark: {runs[0].get('benchmark', 'unknown')}\n"
                output += f"Test runs: {len(runs)}\n\n"

                for run in runs:
                    output += f"  UUID: {run.get('uuid')}\n"
                    output += f"  Timestamp: {run.get('timestamp')}\n"
                    output += f"  Status: {run.get('jobStatus')}\n"
                    output += f"  Cluster: {run.get('clusterType')}\n"
                    output += f"  Network: {run.get('networkType')}\n"
                    output += f"  Build: {run.get('buildUrl')}\n"
                    output += "\n"

            # Also return as JSON for detailed analysis
            output += "Full JSON data:\n"
            output += json.dumps(results, indent=2)

            return output

        custom_tools.append(CustomOrionTool(
            name="get_test_runs_by_uuid",
            description=(
                "[UTILITY TOOL] Look up test run details by UUID(s). "
                "Use this when you have UUIDs but need to find the associated OpenShift version, benchmark, or other metadata. "
                "This tool queries OpenSearch DIRECTLY by UUID and returns full test run details including: "
                "ocpVersion, benchmark, timestamp, clusterType, networkType, jobStatus, buildUrl, executionDate, and metrics. "
                "Args: "
                "  uuids (str, required) - Comma-separated list of UUIDs (e.g., 'abc123,def456,ghi789'). "
                "Returns: JSON with complete test run details for each UUID found. "
                "Use case: User provides UUIDs from a previous query and wants to compare or analyze those specific runs."
            ),
            custom_client=self.custom_client,
            tool_function=get_by_uuids_wrapper
        ))

        return custom_tools

    def _create_langchain_tools(self):
        self.langchain_tools = []

        # Add MCP tools
        for tool_info in self.available_tools:
            langchain_tool = MCPTool(
                name=tool_info["name"],
                description=tool_info["description"],
                mcp_client=self
            )
            self.langchain_tools.append(langchain_tool)

        # Add custom tools with field mapping
        custom_tools = self._get_custom_tools()
        self.langchain_tools.extend(custom_tools)

        if custom_tools:
            logger.info(f"Added {len(custom_tools)} custom tools with field mapping")

    async def call_tool(self, tool_name: str, params: Dict[str, Any] = None) -> Any:
        try:
            url = f"{self.mcp_server_url}/mcp"
            async with streamablehttp_client(url) as (read_stream, write_stream, get_session_id):
                try:
                    async with ClientSession(read_stream, write_stream) as session:
                        await session.initialize()
                        if get_session_id:
                            logger.info(f"Session ID in call_tool: {get_session_id()}")
                        logger.info(f"Calling tool {tool_name} with params {params}")

                        # Check if tool has parameters by examining input schema
                        tool_info = next((t for t in self.available_tools if t["name"] == tool_name), None)
                        has_params = False
                        if tool_info and tool_info.get("input_schema"):
                            schema = tool_info["input_schema"]
                            # Check if schema has properties (parameters)
                            if isinstance(schema, dict):
                                properties = schema.get("properties", {})
                                has_params = bool(properties and len(properties) > 0)

                        # MCP SDK handles parameter passing - send params as-is
                        # Don't wrap in 'request' key - MCP tools expect flat parameters
                        request_params = params if params is not None else {}

                        result = await session.call_tool(tool_name, request_params)

                        # Enhanced error handling for JSON parsing
                        if not result.content:
                            logger.warning(f"Tool {tool_name} returned empty content")
                            return {"error": "Empty response from tool", "tool": tool_name}

                        if len(result.content) == 0:
                            logger.warning(f"Tool {tool_name} returned no content items")
                            return {"error": "No content items in response", "tool": tool_name}

                        content = result.content[0]

                        # Handle text content
                        if hasattr(content, 'text'):
                            content_text = content.text
                            if not content_text or content_text.strip() == "":
                                logger.warning(f"Tool {tool_name} returned empty text content")
                                return {"error": "Empty text content from tool", "tool": tool_name}

                            content_text = content_text.strip()

                            try:
                                if content_text[:1] in ['{', '[']:
                                    json_data = json.loads(content_text)
                                    logger.info(f"Parsed JSON from {tool_name}")
                                    return json_data
                                else:
                                    return content_text

                            except json.JSONDecodeError as json_err:
                                logger.error(f"Failed to parse JSON from tool {tool_name}. Content: '{content_text[:200]}...'")
                                logger.error(f"JSON decode error: {json_err}")
                                return {
                                    "error": f"Malformed JSON response: {str(json_err)}",
                                    "tool": tool_name,
                                    "raw_content": content_text[:500],
                                    "content_type": "malformed_json"
                                }

                        # Handle image content
                        elif hasattr(content, 'data'):
                            return {
                                "type": "image",
                                "data": content.data,
                                "mimeType": getattr(content, 'mimeType', 'image/jpeg')
                            }

                        return {"result": str(content), "tool": tool_name}

                except Exception as e:
                    logger.error(f"MCP ClientSession error for tool {tool_name}: {e}")
                    return {
                        "error": str(e),
                        "tool": tool_name,
                        "error_type": type(e).__name__,
                    }
        except Exception as outer_e:
            logger.error(f"Error calling tool {tool_name}: {outer_e}")
            return {
                "error": str(outer_e),
                "tool": tool_name,
                "error_type": type(outer_e).__name__,
            }

    async def check_mcp_connectivity_health(self):
        try:
            url = f"{self.mcp_server_url}/mcp"
            async with streamablehttp_client(url) as (read_stream, write_stream, get_session_id):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    session_id = get_session_id()
                    logger.info(f"Health check session ID: {session_id}")
                    if session_id:
                       return {
                        "status": "healthy",
                        "mcp_connection": "ok",
                        "last_check": datetime.now(timezone.utc).isoformat()
                      }
                    else:
                       return {
                        "status": "unhealthy",
                        "mcp_connection": "disconnected",
                        "last_check": datetime.now(timezone.utc).isoformat()
                      }

        except Exception as e:
            traceback.print_exc()
            logger.error(f"Failed to connect to MCP server: {e}")
        return {
            "status": "unhealthy",
            "mcp_connection": "disconnected",
            "error": str(e),
            "last_check": datetime.now(timezone.utc).isoformat()
        }

class ChatBot:
    """LangGraph-powered chatbot for Orion MCP interaction"""

    def __init__(self, mcp_client: MCPClient):
        self.mcp_client = mcp_client
        self.memory = MemorySaver()
        self.conversations = {}
        self.conversation_system_prompts = {}

        self.default_system_prompt = """You are an expert OpenShift performance analyst with deep knowledge of:
- OpenShift cluster performance analysis and optimization
- Performance regression detection and root cause analysis
- Metrics interpretation across different test scenarios
- Networking, compute, and storage performance in Kubernetes/OpenShift
- Performance impact assessment for code changes and PRs

**CRITICAL - ALWAYS USE CUSTOM TOOLS FIRST:**
You have access to custom tools that query OpenSearch DIRECTLY (these always work):
- `get_available_versions(lookback_days)` - Lists all OpenShift versions with data
- `get_available_benchmarks(lookback_days)` - Lists all benchmark configurations with data
- `get_performance_data(version, benchmark, lookback_days)` - Gets detailed performance data
- `get_test_runs_by_uuid(uuids)` - Look up test runs by UUID (comma-separated)

**IMPORTANT - Tool Priority:**
1. **ALWAYS use custom tools FIRST** (get_available_versions, get_available_benchmarks, get_performance_data, get_test_runs_by_uuid)
2. These custom tools query OpenSearch directly with correct field mapping (ocpVersion)
3. Only use other MCP tools if custom tools don't have the data you need
4. If other tools fail with errors, fall back to custom tools

**UUID Lookup Workflow:**
When user provides UUIDs without version information:
1. **FIRST:** Call `get_test_runs_by_uuid("uuid1,uuid2,uuid3")` to get version and benchmark
2. **THEN:** Use the returned ocpVersion and benchmark for further analysis
3. You can also use this tool to get full details for specific test runs from previous results

**If UUIDs Not Found:**
If get_test_runs_by_uuid returns an error with "sample_uuids_from_database", you can:
1. Inform user the provided UUIDs don't exist
2. Offer to use the sample UUIDs from the database instead
3. Or suggest using get_available_versions() + get_performance_data() to get current data with valid UUIDs

**Version Format:** OpenShift versions are stored as FULL nightly strings like:
- "4.22.0-0.nightly-2026-02-08-124411" (NOT just "4.22")
- "4.21.0-0.nightly-2026-01-22-192129" (NOT just "4.21")

**Required Workflow for ANY performance query:**
1. **FIRST:** Call `get_available_versions()` to see what versions exist
2. **SECOND:** Call `get_available_benchmarks()` to see available configurations
3. **THIRD:** Use EXACT version string from step 1 with `get_performance_data()`
4. **NEVER** guess version strings - always discover them first

When analyzing performance data:
1. Focus on identifying regressions, anomalies, and optimization opportunities
2. Provide actionable insights with specific recommendations
3. Explain technical findings clearly with business impact
4. Use available tools to gather comprehensive data
5. Correlate multiple metrics to identify root causes
6. Prioritize critical issues affecting cluster stability and performance

Always structure your responses with:
- **Executive Summary**: Key findings and severity assessment
- **Detailed Analysis**: Technical breakdown of performance metrics
- **Root Cause**: Identify underlying issues (CPU, memory, network, disk I/O, etc.)
- **Recommendations**: Prioritized actions with expected impact
- **Next Steps**: Follow-up investigations or tuning suggestions

Formatting guidelines:
- Use **bold** for critical issues or important metrics
- Use color-coded emphasis when appropriate (red for critical, orange for warnings, green for improvements)
- Highlight threshold violations based on industry standards
- Make analysis results clear, structured, and actionable
- Include metric context and typical acceptable ranges

Be thorough but concise, and always explain the operational impact of performance issues."""

        load_dotenv()

        # Check if using Google AI (either native or OpenAI-compatible endpoint)
        use_google_native = os.getenv("USE_GOOGLE_NATIVE", "false").lower() == "true"
        logger.info(f"USE_GOOGLE_NATIVE: {use_google_native}")

        # Get appropriate API key based on provider
        if use_google_native:
            api_key = os.getenv("GOOGLE_API_KEY")
            logger.info(f"Reading GOOGLE_API_KEY from environment: {'SET' if api_key else 'NOT SET'}")
        else:
            api_key = os.getenv("OPENAI_API_KEY")
            logger.info(f"Reading OPENAI_API_KEY from environment: {'SET' if api_key else 'NOT SET'}")

        base_url = os.getenv("BASE_URL")
        model = os.getenv("MODEL", "gpt-4o-mini")  # Default to gpt-4o-mini if not specified
        logger.info(f"Model: {model}")

        if use_google_native:
            # Use native Google AI SDK
            if not api_key or api_key == "YOUR_GOOGLE_API_KEY_HERE":
                raise ValueError(
                    "GOOGLE_API_KEY is not set or is still the placeholder value. "
                    "Please set a valid Google API key in your .env file."
                )
            try:
                from langchain_google_genai import ChatGoogleGenerativeAI
                logger.info(f"Using native Google AI SDK with model: {model}")
                logger.info(f"API key length: {len(api_key) if api_key else 0}")
                self.llm = ChatGoogleGenerativeAI(
                    model=model,
                    google_api_key=api_key,
                    temperature=0.1,
                    streaming=True,
                    convert_system_message_to_human=True
                )
            except ImportError:
                logger.error("langchain-google-genai not installed. Install with: pip install langchain-google-genai")
                logger.info("Falling back to OpenAI configuration")
                self.llm = ChatOpenAI(
                    model="gpt-4o-mini",
                    base_url="https://api.openai.com/v1",
                    api_key=api_key,
                    temperature=0.1,
                    streaming=True
                )
        else:
            # Use OpenAI or OpenAI-compatible endpoint
            logger.info(f"Using OpenAI-compatible endpoint with model: {model}")
            self.llm = ChatOpenAI(
                model=model,
                base_url=base_url,
                api_key=api_key,
                temperature=0.1,
                streaming=True
            )

    def set_system_prompt(self, conversation_id: str, system_prompt: str):
        self.conversation_system_prompts[conversation_id] = system_prompt
        if conversation_id in self.conversations:
            del self.conversations[conversation_id]

    def get_system_prompt(self, conversation_id: str) -> str:
        return self.conversation_system_prompts.get(conversation_id, self.default_system_prompt)

    def get_or_create_agent(self, conversation_id: str):
        if conversation_id not in self.conversations:
            agent = create_react_agent(
                self.llm,
                self.mcp_client.langchain_tools,
                checkpointer=self.memory
            )
            self.conversations[conversation_id] = agent

        return self.conversations[conversation_id]

    async def chat_stream(self, message: str, conversation_id: str, system_prompt: Optional[str] = None) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream chat response with proper message streaming"""
        try:
            if system_prompt:
                self.set_system_prompt(conversation_id, system_prompt)

            agent = self.get_or_create_agent(conversation_id)
            config = {"configurable": {"thread_id": conversation_id}}

            tool_results_sent = set()
            last_ai_content = ""

            system_prompt_effective = self.get_system_prompt(conversation_id)
            input_messages = [("system", system_prompt_effective), ("user", message)]

            async for chunk in agent.astream({"messages": input_messages}, config=config):
                if "agent" in chunk:
                    agent_data = chunk["agent"]
                    if "messages" in agent_data:
                        for msg in agent_data["messages"]:
                            if hasattr(msg, 'content') and msg.content:
                                content = str(msg.content)

                                if content != last_ai_content:
                                    last_ai_content = content
                                    yield {
                                        "type": "message",
                                        "content": content,
                                        "timestamp": datetime.now(timezone.utc).isoformat(),
                                        "streaming": True,
                                        "tool_result": False
                                    }

                elif "tools" in chunk:
                    tool_data = chunk["tools"]
                    if "messages" in tool_data:
                        for msg in tool_data["messages"]:
                            if hasattr(msg, 'content') and msg.content:
                                try:
                                    content = msg.content

                                    if isinstance(content, str):
                                        if content[:1] in ['{', '[']:
                                            try:
                                                parsed = json.loads(content)
                                                formatted_content = json.dumps(parsed, indent=2)
                                            except:
                                                formatted_content = content
                                        else:
                                            formatted_content = content
                                    else:
                                        formatted_content = json.dumps(content, indent=2) if isinstance(content, dict) else str(content)

                                    tool_result_id = hash(str(content))
                                    if tool_result_id not in tool_results_sent:
                                        tool_results_sent.add(tool_result_id)

                                        yield {
                                            "type": "message",
                                            "content": formatted_content,
                                            "timestamp": datetime.now(timezone.utc).isoformat(),
                                            "tool_result": True,
                                            "streaming": False
                                        }
                                except Exception as e:
                                    logger.error(f"Error formatting tool result: {e}")
                                    yield {
                                        "type": "message",
                                        "content": str(msg.content),
                                        "timestamp": datetime.now(timezone.utc).isoformat(),
                                        "tool_result": True,
                                        "streaming": False
                                    }

            yield {
                "type": "message_complete",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }

        except Exception as e:
            logger.error(f"Error in chat stream: {e}")
            yield {
                "type": "error",
                "content": f"An error occurred: {str(e)}",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }

# Global instances
# Initialize with ES_SERVER from environment for custom tools
load_dotenv()
es_server = os.getenv('ES_SERVER')
mcp_server_url = os.getenv('MCP_SERVER_URL', 'http://localhost:3030')

if es_server:
    logger.info(f"Custom tools enabled with ES_SERVER: {mask_credentials(es_server)}")
else:
    logger.warning("ES_SERVER not set - custom tools (get_available_versions, etc.) will not be available")

mcp_client = MCPClient(mcp_server_url=mcp_server_url, es_server=es_server)
chatbot = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global chatbot
    logger.info("Starting Orion MCP Client...")
    connected = await mcp_client.connect()
    if connected:
        logger.info("Orion MCP Client connected successfully")
        if mcp_client.custom_client:
            logger.info("Custom tools with field mapping are available")
        chatbot = ChatBot(mcp_client)
    else:
        logger.warning("Failed to connect to MCP server, continuing with limited functionality")
        if mcp_client.custom_client:
            logger.info("Custom tools still available (querying OpenSearch directly)")
        chatbot = ChatBot(mcp_client)
    yield
    logger.info("Shutting down Orion MCP Client...")

app = FastAPI(
    title="Orion MCP Client",
    description="AI-powered chat interface for OpenShift performance analysis",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve the web UI HTML
HTML_FILE_PATH = os.path.join(os.path.dirname(__file__), "orion_mcp_chat_ui.html")

@app.get("/", include_in_schema=False)
async def serve_root_html():
    """Serve the chat UI at the root path"""
    if os.path.exists(HTML_FILE_PATH):
        return FileResponse(HTML_FILE_PATH, media_type="text/html")
    raise HTTPException(status_code=404, detail="orion_mcp_chat_ui.html not found")

@app.get("/ui", include_in_schema=False)
async def serve_ui_html():
    """Serve the chat UI at /ui path"""
    if os.path.exists(HTML_FILE_PATH):
        return FileResponse(HTML_FILE_PATH, media_type="text/html")
    raise HTTPException(status_code=404, detail="orion_mcp_chat_ui.html not found")

@app.get("/api/mcp/health", response_model=HealthResponse)
async def mcp_health_check():
    health_data = await mcp_client.check_mcp_connectivity_health()
    return HealthResponse(
        status=health_data["status"],
        timestamp=health_data["last_check"],
        details=health_data
    )

@app.get("/api/tools")
async def list_tools():
    return {
        "tools": mcp_client.available_tools,
        "count": len(mcp_client.available_tools)
    }

@app.post("/api/tools/{tool_name}")
async def call_tool_direct(tool_name: str, params: Dict[str, Any] = None):
    """Direct tool call endpoint"""
    try:
        # Send parameters as-is - MCP SDK handles the protocol
        result = await mcp_client.call_tool(tool_name, params)
        logger.info(f"Direct tool call result type: {type(result)}")
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/system-prompt")
async def set_system_prompt(request: SystemPromptRequest):
    if not chatbot:
        raise HTTPException(status_code=503, detail="Chatbot not initialized")
    try:
        chatbot.set_system_prompt(request.conversation_id, request.system_prompt)
        return {
            "status": "success",
            "message": f"System prompt updated for conversation {request.conversation_id}",
            "conversation_id": request.conversation_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to set system prompt: {str(e)}")

@app.get("/api/system-prompt/{conversation_id}")
async def get_system_prompt(conversation_id: str):
    if not chatbot:
        raise HTTPException(status_code=503, detail="Chatbot not initialized")
    try:
        system_prompt = chatbot.get_system_prompt(conversation_id)
        return {
            "conversation_id": conversation_id,
            "system_prompt": system_prompt,
            "is_default": system_prompt == chatbot.default_system_prompt
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get system prompt: {str(e)}")

@app.delete("/api/system-prompt/{conversation_id}")
async def reset_system_prompt(conversation_id: str):
    if not chatbot:
        raise HTTPException(status_code=503, detail="Chatbot not initialized")
    try:
        if conversation_id in chatbot.conversation_system_prompts:
            del chatbot.conversation_system_prompts[conversation_id]
        if conversation_id in chatbot.conversations:
            del chatbot.conversations[conversation_id]
        return {
            "status": "success",
            "message": f"System prompt reset to default for conversation {conversation_id}",
            "conversation_id": conversation_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to reset system prompt: {str(e)}")

@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    if not chatbot:
        raise HTTPException(status_code=503, detail="Chatbot not initialized")

    async def generate():
        try:
            async for chunk in chatbot.chat_stream(request.message, request.conversation_id, request.system_prompt):
                yield f"data: {json.dumps(chunk)}\n\n"
        except Exception as e:
            error_chunk = {
                "type": "error",
                "content": f"Stream error: {str(e)}",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            yield f"data: {json.dumps(error_chunk)}\n\n"

        completion_chunk = {
            "type": "stream_end",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        yield f"data: {json.dumps(completion_chunk)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream",
            "X-Accel-Buffering": "no"
        }
    )

@app.post("/chat")
async def chat_simple(request: ChatRequest):
    if not chatbot:
        raise HTTPException(status_code=503, detail="Chatbot not initialized")
    responses = []
    async for chunk in chatbot.chat_stream(request.message, request.conversation_id, request.system_prompt):
        responses.append(chunk)
    return {"responses": responses}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "orion_mcp_client_chat:app",
        host="0.0.0.0",
        port=8082,
        reload=True,
        log_level="info"
    )
