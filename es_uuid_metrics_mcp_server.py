#!/usr/bin/env python3
"""
UUID Metrics MCP Server

A Model Context Protocol (MCP) server for querying OpenShift performance metrics
by UUID from Elasticsearch/OpenSearch.

This server provides tools to:
- Search test runs by UUID
- Get metrics for specific UUIDs
- Compare multiple test runs
- List available indices
"""

import os
import json
import logging
from typing import Any, Optional, List, Dict
from datetime import datetime

import requests
from requests.auth import HTTPBasicAuth
import mcp.types as types
from mcp.server import Server
from mcp.server.stdio import stdio_server

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Elasticsearch configuration
ES_SERVER = os.getenv('ES_SERVER')
if not ES_SERVER:
    raise ValueError("ES_SERVER environment variable must be set")

# Parse credentials from ES_SERVER
ES_HOST = ES_SERVER
ES_AUTH = None

if "@" in ES_SERVER:
    import re
    match = re.search(r'(https?://)([^:]+):([^@]+)@(.+)', ES_SERVER)
    if match:
        protocol = match.group(1)
        username = match.group(2)
        password = match.group(3)
        host = match.group(4)
        ES_AUTH = HTTPBasicAuth(username, password)
        ES_HOST = f"{protocol}{host}"

logger.info(f"Connected to Elasticsearch: {ES_HOST}")

# Default index pattern - can be overridden
DEFAULT_INDEX_PATTERN = os.getenv('ES_INDEX_PATTERN', '*kube-burner*,*ripsaw*,*perf*')

class ElasticsearchClient:
    """Client for querying Elasticsearch"""

    def __init__(self, host: str, auth: Optional[HTTPBasicAuth] = None):
        self.host = host
        self.auth = auth

    def search(self, index_pattern: str, query: dict, size: int = 100) -> dict:
        """Execute a search query"""
        url = f"{self.host}/{index_pattern}/_search"

        try:
            response = requests.post(
                url,
                json=query,
                auth=self.auth,
                verify=False,  # Disable SSL verification
                timeout=30,
                headers={'Content-Type': 'application/json'}
            )

            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "error": f"HTTP {response.status_code}",
                    "message": response.text[:500]
                }
        except Exception as e:
            return {
                "error": "Connection error",
                "message": str(e)
            }

    def get_indices(self) -> List[str]:
        """List all indices"""
        url = f"{self.host}/_cat/indices?format=json"

        try:
            response = requests.get(
                url,
                auth=self.auth,
                verify=False,
                timeout=10
            )

            if response.status_code == 200:
                indices = response.json()
                return [idx['index'] for idx in indices]
            else:
                return []
        except Exception as e:
            logger.error(f"Failed to get indices: {e}")
            return []

# Initialize ES client
es_client = ElasticsearchClient(ES_HOST, ES_AUTH)

# Initialize MCP server
app = Server("uuid-metrics-server")

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    """List available MCP tools"""
    return [
        types.Tool(
            name="search_by_uuid",
            description=(
                "Search for test run metrics by UUID. "
                "Returns complete test run data including metadata, metrics, and performance data. "
                "Parameters: "
                "  uuid (str, required) - Single UUID to search for. "
                "  index_pattern (str, optional) - Elasticsearch index pattern (default: all performance indices). "
                "Example: search_by_uuid(uuid='abc-123-def')"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "uuid": {
                        "type": "string",
                        "description": "UUID of the test run to search for"
                    },
                    "index_pattern": {
                        "type": "string",
                        "description": f"Index pattern to search (default: {DEFAULT_INDEX_PATTERN})",
                        "default": DEFAULT_INDEX_PATTERN
                    }
                },
                "required": ["uuid"]
            }
        ),
        types.Tool(
            name="search_multiple_uuids",
            description=(
                "Search for multiple test runs by their UUIDs. "
                "Returns data for all matching UUIDs. "
                "Parameters: "
                "  uuids (array of strings, required) - List of UUIDs to search for. "
                "  index_pattern (str, optional) - Elasticsearch index pattern. "
                "Example: search_multiple_uuids(uuids=['abc-123', 'def-456'])"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "uuids": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Array of UUIDs to search for"
                    },
                    "index_pattern": {
                        "type": "string",
                        "description": f"Index pattern to search (default: {DEFAULT_INDEX_PATTERN})",
                        "default": DEFAULT_INDEX_PATTERN
                    }
                },
                "required": ["uuids"]
            }
        ),
        types.Tool(
            name="get_uuid_metrics",
            description=(
                "Get specific metrics for a UUID. "
                "Extracts only the metrics field from the test run data. "
                "Parameters: "
                "  uuid (str, required) - UUID of the test run. "
                "  metric_names (array, optional) - Specific metric names to extract. "
                "Example: get_uuid_metrics(uuid='abc-123', metric_names=['podLatency', 'throughput'])"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "uuid": {
                        "type": "string",
                        "description": "UUID of the test run"
                    },
                    "metric_names": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional list of specific metric names to extract"
                    },
                    "index_pattern": {
                        "type": "string",
                        "description": f"Index pattern to search (default: {DEFAULT_INDEX_PATTERN})",
                        "default": DEFAULT_INDEX_PATTERN
                    }
                },
                "required": ["uuid"]
            }
        ),
        types.Tool(
            name="compare_uuids",
            description=(
                "Compare metrics between two or more test runs. "
                "Returns side-by-side comparison of common metrics. "
                "Parameters: "
                "  uuids (array, required) - List of UUIDs to compare (2-10 UUIDs). "
                "Example: compare_uuids(uuids=['uuid1', 'uuid2', 'uuid3'])"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "uuids": {
                        "type": "array",
                        "items": {"type": "string"},
                        "minItems": 2,
                        "maxItems": 10,
                        "description": "Array of UUIDs to compare"
                    },
                    "index_pattern": {
                        "type": "string",
                        "description": f"Index pattern to search (default: {DEFAULT_INDEX_PATTERN})",
                        "default": DEFAULT_INDEX_PATTERN
                    }
                },
                "required": ["uuids"]
            }
        ),
        types.Tool(
            name="list_indices",
            description=(
                "List all available Elasticsearch indices. "
                "Useful for discovering which index contains your data. "
                "No parameters required."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "filter": {
                        "type": "string",
                        "description": "Optional filter pattern (e.g., 'kube-burner', 'perf')"
                    }
                }
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[types.TextContent]:
    """Handle tool calls"""

    try:
        if name == "search_by_uuid":
            result = await search_by_uuid(
                uuid=arguments["uuid"],
                index_pattern=arguments.get("index_pattern", DEFAULT_INDEX_PATTERN)
            )

        elif name == "search_multiple_uuids":
            result = await search_multiple_uuids(
                uuids=arguments["uuids"],
                index_pattern=arguments.get("index_pattern", DEFAULT_INDEX_PATTERN)
            )

        elif name == "get_uuid_metrics":
            result = await get_uuid_metrics(
                uuid=arguments["uuid"],
                metric_names=arguments.get("metric_names"),
                index_pattern=arguments.get("index_pattern", DEFAULT_INDEX_PATTERN)
            )

        elif name == "compare_uuids":
            result = await compare_uuids(
                uuids=arguments["uuids"],
                index_pattern=arguments.get("index_pattern", DEFAULT_INDEX_PATTERN)
            )

        elif name == "list_indices":
            result = await list_indices_tool(
                filter_pattern=arguments.get("filter")
            )

        else:
            result = {"error": f"Unknown tool: {name}"}

        return [types.TextContent(
            type="text",
            text=json.dumps(result, indent=2)
        )]

    except Exception as e:
        logger.error(f"Error calling tool {name}: {e}", exc_info=True)
        return [types.TextContent(
            type="text",
            text=json.dumps({
                "error": str(e),
                "tool": name
            }, indent=2)
        )]

async def search_by_uuid(uuid: str, index_pattern: str) -> dict:
    """Search for a single UUID"""
    query = {
        "size": 100,
        "query": {
            "bool": {
                "should": [
                    {"term": {"uuid": uuid}},
                    {"term": {"uuid.keyword": uuid}}
                ],
                "minimum_should_match": 1
            }
        },
        "sort": [{"timestamp": {"order": "desc"}}]
    }

    result = es_client.search(index_pattern, query)

    if "error" in result:
        return result

    hits = result.get("hits", {}).get("hits", [])

    if not hits:
        return {
            "error": "UUID not found",
            "uuid": uuid,
            "searched_indices": index_pattern,
            "suggestion": "Try list_indices tool to see available indices"
        }

    # Return all documents with this UUID
    documents = []
    for hit in hits:
        doc = hit["_source"]
        doc["_index"] = hit["_index"]
        doc["_score"] = hit.get("_score")
        documents.append(doc)

    return {
        "uuid": uuid,
        "found": len(documents),
        "documents": documents
    }

async def search_multiple_uuids(uuids: List[str], index_pattern: str) -> dict:
    """Search for multiple UUIDs"""
    query = {
        "size": 1000,
        "query": {
            "bool": {
                "should": [
                    {"terms": {"uuid": uuids}},
                    {"terms": {"uuid.keyword": uuids}}
                ],
                "minimum_should_match": 1
            }
        },
        "sort": [{"timestamp": {"order": "desc"}}]
    }

    result = es_client.search(index_pattern, query)

    if "error" in result:
        return result

    hits = result.get("hits", {}).get("hits", [])

    # Group by UUID
    by_uuid = {}
    for hit in hits:
        doc = hit["_source"]
        doc_uuid = doc.get("uuid")
        if doc_uuid:
            if doc_uuid not in by_uuid:
                by_uuid[doc_uuid] = []
            doc["_index"] = hit["_index"]
            by_uuid[doc_uuid].append(doc)

    found_uuids = list(by_uuid.keys())
    missing_uuids = [u for u in uuids if u not in found_uuids]

    return {
        "requested": len(uuids),
        "found": len(found_uuids),
        "missing": missing_uuids,
        "results": by_uuid
    }

async def get_uuid_metrics(uuid: str, metric_names: Optional[List[str]], index_pattern: str) -> dict:
    """Get metrics for a UUID"""
    # First find the document
    search_result = await search_by_uuid(uuid, index_pattern)

    if "error" in search_result:
        return search_result

    documents = search_result.get("documents", [])
    if not documents:
        return {"error": "No documents found"}

    # Extract metrics from all documents
    all_metrics = []
    for doc in documents:
        metrics = doc.get("metrics", {})

        if metric_names:
            # Filter specific metrics
            filtered = {k: v for k, v in metrics.items() if k in metric_names}
            if filtered:
                all_metrics.append({
                    "index": doc.get("_index"),
                    "timestamp": doc.get("timestamp"),
                    "metricName": doc.get("metricName"),
                    "metrics": filtered
                })
        else:
            # Return all metrics
            all_metrics.append({
                "index": doc.get("_index"),
                "timestamp": doc.get("timestamp"),
                "metricName": doc.get("metricName"),
                "jobName": doc.get("jobName"),
                "metrics": metrics
            })

    return {
        "uuid": uuid,
        "documents": len(all_metrics),
        "data": all_metrics
    }

async def compare_uuids(uuids: List[str], index_pattern: str) -> dict:
    """Compare metrics between multiple UUIDs"""
    # Get data for all UUIDs
    search_result = await search_multiple_uuids(uuids, index_pattern)

    if "error" in search_result:
        return search_result

    results = search_result.get("results", {})

    if not results:
        return {"error": "No data found for any UUID"}

    # Extract metadata for comparison
    comparison = {}
    for uuid_val, docs in results.items():
        if docs:
            doc = docs[0]  # Use first document
            comparison[uuid_val] = {
                "ocpVersion": doc.get("ocpVersion") or doc.get("metadata", {}).get("ocpVersion"),
                "benchmark": doc.get("benchmark") or doc.get("jobName"),
                "timestamp": doc.get("timestamp"),
                "clusterType": doc.get("clusterType"),
                "networkType": doc.get("networkType"),
                "jobStatus": doc.get("jobStatus"),
                "metricName": doc.get("metricName"),
                "metrics": doc.get("metrics", {}),
                "documents_count": len(docs)
            }

    return {
        "comparison": comparison,
        "total_uuids": len(uuids),
        "found_uuids": len(comparison),
        "missing_uuids": search_result.get("missing", [])
    }

async def list_indices_tool(filter_pattern: Optional[str]) -> dict:
    """List available indices"""
    indices = es_client.get_indices()

    if filter_pattern:
        indices = [idx for idx in indices if filter_pattern.lower() in idx.lower()]

    # Categorize by type
    categorized = {
        "kube-burner": [],
        "ripsaw": [],
        "perf": [],
        "other": []
    }

    for idx in indices:
        if "kube-burner" in idx.lower() or "kube_burner" in idx.lower():
            categorized["kube-burner"].append(idx)
        elif "ripsaw" in idx.lower():
            categorized["ripsaw"].append(idx)
        elif "perf" in idx.lower():
            categorized["perf"].append(idx)
        else:
            categorized["other"].append(idx)

    return {
        "total": len(indices),
        "filtered": len(indices) if filter_pattern else None,
        "filter": filter_pattern,
        "indices": categorized
    }

async def main():
    """Run the MCP server"""
    logger.info("Starting UUID Metrics MCP Server")
    logger.info(f"Elasticsearch: {ES_HOST}")
    logger.info(f"Default index pattern: {DEFAULT_INDEX_PATTERN}")

    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
