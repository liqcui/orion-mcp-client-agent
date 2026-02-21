#!/usr/bin/env python3
"""
Orion MCP HTTP Server

FastAPI server that exposes Orion MCP tools via REST API for use with LangGraph agents.
Provides streamable HTTP endpoints for querying OpenSearch metrics.

Usage:
    python3 orion_mcp_http_server.py

Access:
    http://localhost:3030/docs - API documentation
    http://localhost:3030/mcp/call_tool - Call MCP tools
    http://localhost:3030/mcp/list_tools - List available tools
"""

import os
import asyncio
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Import the MCP client for connecting to orion_mcp server
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import httpx


# ============================================================================
# Pydantic Models
# ============================================================================

class ToolCallRequest(BaseModel):
    """Request model for calling an MCP tool"""
    tool_name: str
    arguments: Dict[str, Any] = {}


class ToolCallResponse(BaseModel):
    """Response model for tool calls"""
    result: Any
    tool_name: str
    success: bool
    error: Optional[str] = None


class ToolInfo(BaseModel):
    """Information about an available tool"""
    name: str
    description: str
    parameters: Dict[str, Any]


# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(
    title="Orion MCP HTTP Server",
    description="REST API for Orion MCP Server - Query OpenSearch metrics",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global MCP client
mcp_client: Optional[OrionMCPClient] = None


# ============================================================================
# Startup/Shutdown
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize MCP client on startup"""
    global mcp_client

    # Get MCP server URL from environment
    mcp_url = os.getenv("MCP_SERVER_URL", "http://localhost:3030")

    print(f"Connecting to MCP server: {mcp_url}")
    mcp_client = OrionMCPClient(mcp_url)

    try:
        await mcp_client.initialize()
        print("✅ Connected to Orion MCP Server")
    except Exception as e:
        print(f"⚠️  Warning: Could not connect to MCP server: {e}")
        print("   Starting HTTP server anyway...")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global mcp_client
    if mcp_client:
        await mcp_client.close()
        print("✅ MCP client closed")


# ============================================================================
# Health Check
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "mcp_connected": mcp_client is not None
    }


# ============================================================================
# MCP Endpoints
# ============================================================================

@app.get("/mcp/list_tools", response_model=List[ToolInfo])
async def list_tools():
    """
    List all available MCP tools

    Returns:
        List of available tools with their descriptions and parameters
    """
    if not mcp_client:
        raise HTTPException(status_code=503, detail="MCP client not initialized")

    try:
        tools = await mcp_client.list_tools()
        return [
            {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": tool.inputSchema if hasattr(tool, 'inputSchema') else {}
            }
            for tool in tools.tools
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list tools: {str(e)}")


@app.post("/mcp/call_tool", response_model=ToolCallResponse)
async def call_tool(request: ToolCallRequest):
    """
    Call an MCP tool

    Args:
        request: Tool call request with tool_name and arguments

    Returns:
        Tool execution result
    """
    if not mcp_client:
        raise HTTPException(status_code=503, detail="MCP client not initialized")

    try:
        result = await mcp_client._call_tool(request.tool_name, request.arguments)

        return {
            "result": result,
            "tool_name": request.tool_name,
            "success": True,
            "error": None
        }
    except Exception as e:
        return {
            "result": None,
            "tool_name": request.tool_name,
            "success": False,
            "error": str(e)
        }


# ============================================================================
# Convenience Endpoints
# ============================================================================

@app.get("/mcp/search/{uuid}")
async def search_by_uuid(
    uuid: str,
    index_pattern: str = "*",
    size: int = 100
):
    """
    Search for a UUID in OpenSearch

    Args:
        uuid: UUID to search for
        index_pattern: Index pattern to search (default: *)
        size: Maximum results (default: 100)

    Returns:
        Search results
    """
    if not mcp_client:
        raise HTTPException(status_code=503, detail="MCP client not initialized")

    try:
        result = await mcp_client._call_tool(
            "search_by_uuid",
            {"uuid": uuid, "index_pattern": index_pattern, "size": size}
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/mcp/compare")
async def compare_uuids(
    uuids: List[str],
    index_pattern: str = "*"
):
    """
    Compare multiple UUIDs

    Args:
        uuids: List of UUIDs to compare
        index_pattern: Index pattern to search

    Returns:
        Comparison results
    """
    if not mcp_client:
        raise HTTPException(status_code=503, detail="MCP client not initialized")

    if len(uuids) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 UUIDs")

    if len(uuids) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 UUIDs allowed")

    try:
        result = await mcp_client._call_tool(
            "compare_uuids",
            {"uuids": uuids, "index_pattern": index_pattern}
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/mcp/indices")
async def list_indices(filter_pattern: Optional[str] = None):
    """
    List available Elasticsearch indices

    Args:
        filter_pattern: Optional filter pattern

    Returns:
        List of indices
    """
    if not mcp_client:
        raise HTTPException(status_code=503, detail="MCP client not initialized")

    try:
        args = {"filter": filter_pattern} if filter_pattern else {}
        result = await mcp_client._call_tool("list_indices", args)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Main
# ============================================================================

def main():
    """Start the HTTP server"""
    import sys

    # Check if ES_SERVER is set (needed by the underlying MCP client)
    if not os.getenv("ES_SERVER"):
        print("⚠️  Warning: ES_SERVER environment variable not set", file=sys.stderr)
        print("   Set it with: export ES_SERVER='https://user:pass@host'", file=sys.stderr)
        print("   Starting server anyway...", file=sys.stderr)
        print()

    port = int(os.getenv("PORT", "3030"))
    host = os.getenv("HOST", "0.0.0.0")

    print("="*80)
    print("Orion MCP HTTP Server")
    print("="*80)
    print(f"Starting server on http://{host}:{port}")
    print()
    print("Endpoints:")
    print(f"  📖 API Docs:    http://localhost:{port}/docs")
    print(f"  ❤️  Health:      http://localhost:{port}/health")
    print(f"  🔧 List Tools:  http://localhost:{port}/mcp/list_tools")
    print(f"  ⚡ Call Tool:   http://localhost:{port}/mcp/call_tool")
    print()
    print("Convenience endpoints:")
    print(f"  🔍 Search:      http://localhost:{port}/mcp/search/{{uuid}}")
    print(f"  📊 Compare:     http://localhost:{port}/mcp/compare")
    print(f"  📂 Indices:     http://localhost:{port}/mcp/indices")
    print("="*80)
    print()

    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info"
    )


if __name__ == "__main__":
    main()
