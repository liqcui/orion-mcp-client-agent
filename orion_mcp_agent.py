#!/usr/bin/env python3
"""
Orion MCP AI Agent using LangGraph

An AI agent that integrates with Orion MCP Server via HTTP to query,
analyze, and compare OpenShift performance metrics across test runs.

Features:
- StateGraph-based agent architecture
- HTTP MCP server integration (streamable)
- Query metrics by UUID
- Compare metrics across multiple test runs
- Historical metrics analysis
- Natural language interface

Requirements:
- langgraph >= 0.3
- langchain
- langchain-openai (or langchain-google-genai)
"""

import os
import json
import asyncio
from typing import TypedDict, Annotated, Sequence, Optional, List, Dict, Any
from datetime import datetime
from operator import add

# LangGraph imports
from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode

# LangChain imports
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI

# HTTP client for MCP
import httpx
from mcp import ClientSession
from mcp.client.sse import sse_client


# ============================================================================
# MCP HTTP Client
# ============================================================================

class MCPHTTPClient:
    """HTTP client for Orion MCP Server using streamable HTTP (SSE)"""

    def __init__(self, base_url: str = "http://localhost:3030"):
        self.base_url = base_url
        self.session: Optional[ClientSession] = None
        self._session_context = None

    async def _ensure_session(self):
        """Ensure MCP session is initialized"""
        if self.session is None:
            # Connect using SSE client
            sse_transport = sse_client(self.base_url)
            self._session_context = sse_transport
            read, write = await self._session_context.__aenter__()
            self.session = ClientSession(read, write)
            await self.session.__aenter__()

    async def call_tool(self, tool_name: str, arguments: dict) -> dict:
        """Call an MCP tool via HTTP"""
        try:
            await self._ensure_session()

            # Call the tool using MCP protocol
            result = await self.session.call_tool(tool_name, arguments)

            # Extract content from result
            if hasattr(result, 'content') and result.content:
                # Return first content item's text
                if len(result.content) > 0:
                    return {"result": result.content[0].text}

            return {"result": str(result)}
        except Exception as e:
            return {
                "error": str(e),
                "tool_name": tool_name
            }

    async def list_tools(self) -> List[dict]:
        """List available MCP tools"""
        try:
            await self._ensure_session()
            tools_result = await self.session.list_tools()

            # Convert to dict format
            return [
                {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.inputSchema if hasattr(tool, 'inputSchema') else {}
                }
                for tool in tools_result.tools
            ]
        except Exception as e:
            print(f"Error listing tools: {e}")
            return []

    async def close(self):
        """Close MCP session"""
        if self.session:
            await self.session.__aexit__(None, None, None)
        if self._session_context:
            await self._session_context.__aexit__(None, None, None)


# Global MCP client instance
mcp_client = MCPHTTPClient()


# ============================================================================
# Agent State Definition
# ============================================================================

class AgentState(TypedDict):
    """State for the Metrics Analysis Agent"""
    messages: Annotated[Sequence[BaseMessage], add]
    query_results: Dict[str, Any]  # Store query results
    metrics_history: List[Dict[str, Any]]  # Historical metrics
    comparison_data: Optional[Dict[str, Any]]  # Comparison results
    current_task: str  # Current task being performed
    error: Optional[str]  # Error message if any


# ============================================================================
# LangChain Tools for MCP Integration
# ============================================================================

@tool
async def query_uuid_metrics(uuid: str, index_pattern: str = "*") -> str:
    """
    Query performance metrics for a specific UUID from OpenSearch.

    Args:
        uuid: The UUID of the test run to query
        index_pattern: Optional index pattern to search (default: *)

    Returns:
        JSON string containing metrics data including cluster info and performance metrics
    """
    result = await mcp_client.call_tool(
        "search_by_uuid",
        {"uuid": uuid, "index_pattern": index_pattern}
    )

    if "error" in result:
        return json.dumps({"error": result["error"], "uuid": uuid})

    # Parse result - it comes as {"result": "json_string"}
    if "result" in result:
        try:
            data = json.loads(result["result"])
        except:
            data = result
    else:
        data = result

    # Extract key information
    documents = data.get("documents", [])
    if not documents:
        return json.dumps({"error": "No data found", "uuid": uuid})

    # Get metadata from first document
    first_doc = documents[0]
    metadata = {
        "uuid": uuid,
        "cluster": first_doc.get("clusterName", "N/A"),
        "ocpVersion": first_doc.get("ocpVersion", "N/A"),
        "benchmark": first_doc.get("benchmark", "N/A"),
        "status": first_doc.get("jobStatus", "N/A"),
        "platform": first_doc.get("platform", "N/A"),
        "executionDate": first_doc.get("executionDate", "N/A"),
        "totalNodes": first_doc.get("totalNodesCount", "N/A")
    }

    # Extract unique metric names
    metric_names = set()
    for doc in documents:
        if doc.get("metricName"):
            metric_names.add(doc.get("metricName"))

    return json.dumps({
        "uuid": uuid,
        "metadata": metadata,
        "total_documents": len(documents),
        "unique_metrics": list(metric_names)[:20],  # Limit to 20 for brevity
        "sample_data": documents[:3]  # Include 3 sample documents
    }, indent=2)


@tool
async def compare_uuids(uuid_list: List[str], index_pattern: str = "*") -> str:
    """
    Compare metrics across multiple UUIDs (test runs).

    Args:
        uuid_list: List of UUIDs to compare (2-10 UUIDs)
        index_pattern: Optional index pattern to search

    Returns:
        JSON string with comparison results including common metrics and differences
    """
    if len(uuid_list) < 2:
        return json.dumps({"error": "Need at least 2 UUIDs to compare"})

    if len(uuid_list) > 10:
        return json.dumps({"error": "Maximum 10 UUIDs allowed for comparison"})

    # Query each UUID
    all_data = {}
    for uuid in uuid_list:
        result = await mcp_client.call_tool(
            "search_by_uuid",
            {"uuid": uuid, "index_pattern": index_pattern}
        )

        # Parse result
        if "result" in result:
            try:
                data = json.loads(result["result"])
            except:
                data = result
        else:
            data = result

        if "error" not in data and data.get("documents"):
            documents = data["documents"]
            first_doc = documents[0]

            # Collect metrics
            metrics = {}
            for doc in documents:
                metric_name = doc.get("metricName")
                if metric_name and "value" in doc:
                    if metric_name not in metrics:
                        metrics[metric_name] = []
                    metrics[metric_name].append(doc["value"])

            # Calculate averages
            avg_metrics = {}
            for metric_name, values in metrics.items():
                if values:
                    avg_metrics[metric_name] = sum(values) / len(values)

            all_data[uuid] = {
                "metadata": {
                    "cluster": first_doc.get("clusterName", "N/A"),
                    "ocpVersion": first_doc.get("ocpVersion", "N/A"),
                    "status": first_doc.get("jobStatus", "N/A"),
                    "executionDate": first_doc.get("executionDate", "N/A")
                },
                "metrics": avg_metrics
            }

    # Find common metrics
    if all_data:
        metric_sets = [set(data["metrics"].keys()) for data in all_data.values()]
        common_metrics = set.intersection(*metric_sets) if metric_sets else set()

        comparison = {
            "total_uuids": len(uuid_list),
            "found_uuids": len(all_data),
            "common_metrics": list(common_metrics)[:10],  # Limit to 10
            "data": {}
        }

        # Add comparison data
        for uuid, data in all_data.items():
            comparison["data"][uuid] = {
                "metadata": data["metadata"],
                "common_metric_values": {
                    metric: data["metrics"][metric]
                    for metric in list(common_metrics)[:10]
                    if metric in data["metrics"]
                }
            }

        return json.dumps(comparison, indent=2)

    return json.dumps({"error": "No data found for any UUID"})


@tool
async def list_available_indices(filter_pattern: str = "") -> str:
    """
    List available Elasticsearch indices.

    Args:
        filter_pattern: Optional filter pattern (e.g., 'kube', 'perf')

    Returns:
        JSON string with list of available indices
    """
    result = await mcp_client.call_tool(
        "list_indices",
        {"filter": filter_pattern} if filter_pattern else {}
    )

    if "error" in result:
        return json.dumps({"error": result["error"]})

    return json.dumps(result, indent=2)


@tool
async def get_uuid_specific_metrics(
    uuid: str,
    metric_names: List[str],
    index_pattern: str = "*"
) -> str:
    """
    Get specific metrics for a UUID.

    Args:
        uuid: The UUID to query
        metric_names: List of specific metric names to extract
        index_pattern: Optional index pattern

    Returns:
        JSON string with requested metrics
    """
    result = await mcp_client.call_tool(
        "get_uuid_metrics",
        {
            "uuid": uuid,
            "metric_names": metric_names,
            "index_pattern": index_pattern
        }
    )

    return json.dumps(result, indent=2)


# ============================================================================
# Agent Nodes
# ============================================================================

async def analyze_query(state: AgentState) -> AgentState:
    """Analyze the user query and decide what action to take"""
    messages = state["messages"]
    last_message = messages[-1].content if messages else ""

    # Simple task classification
    task = "query"
    if any(word in last_message.lower() for word in ["compare", "comparison", "versus", "vs"]):
        task = "compare"
    elif "list" in last_message.lower() or "indices" in last_message.lower():
        task = "list_indices"
    elif "history" in last_message.lower() or "historical" in last_message.lower():
        task = "history"

    return {
        **state,
        "current_task": task
    }


async def call_llm(state: AgentState) -> AgentState:
    """Call the LLM to process the request"""
    messages = state["messages"]

    # Initialize LLM with tools
    use_google_native = os.getenv("USE_GOOGLE_NATIVE", "false").lower() == "true"
    model = os.getenv("MODEL", "gpt-4o-mini")

    if use_google_native:
        # Use native Google AI SDK
        llm = ChatGoogleGenerativeAI(
            model=model,
            temperature=0,
            google_api_key=os.getenv("GOOGLE_API_KEY")
        )
    else:
        # Use OpenAI or OpenAI-compatible endpoint
        llm_kwargs = {
            "model": model,
            "temperature": 0
        }
        base_url = os.getenv("BASE_URL")
        if base_url:
            llm_kwargs["base_url"] = base_url

        llm = ChatOpenAI(**llm_kwargs)

    # Bind tools to LLM
    tools = [
        query_uuid_metrics,
        compare_uuids,
        list_available_indices,
        get_uuid_specific_metrics
    ]
    llm_with_tools = llm.bind_tools(tools)

    # System message
    system_message = SystemMessage(
        content="""You are a helpful AI assistant specialized in analyzing OpenShift performance metrics.
You have access to tools that query an Elasticsearch database containing test run metrics.

Your capabilities:
1. Query metrics for specific UUIDs (test runs)
2. Compare metrics across multiple test runs
3. List available indices
4. Analyze historical performance trends

When comparing metrics, focus on:
- Performance differences (CPU, memory, latency)
- Status (success vs failure)
- OCP version differences
- Cluster configuration differences

Always provide clear, actionable insights based on the data."""
    )

    # Call LLM
    response = await llm_with_tools.ainvoke([system_message] + list(messages))

    return {
        **state,
        "messages": [response]
    }


async def execute_tools(state: AgentState) -> AgentState:
    """Execute any tool calls from the LLM"""
    messages = state["messages"]
    last_message = messages[-1]

    # Check if there are tool calls
    if not hasattr(last_message, "tool_calls") or not last_message.tool_calls:
        return state

    # Execute tool calls
    tool_node = ToolNode([
        query_uuid_metrics,
        compare_uuids,
        list_available_indices,
        get_uuid_specific_metrics
    ])

    result = await tool_node.ainvoke(state)
    return result


def should_continue(state: AgentState) -> str:
    """Determine if we should continue or end"""
    messages = state["messages"]
    last_message = messages[-1]

    # If the last message has tool calls, we should execute them
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "execute_tools"

    # Otherwise, we're done
    return "end"


# ============================================================================
# Agent Graph Construction
# ============================================================================

def create_agent() -> StateGraph:
    """Create the LangGraph agent"""

    # Create the graph
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("analyze", analyze_query)
    workflow.add_node("call_llm", call_llm)
    workflow.add_node("execute_tools", execute_tools)

    # Add edges
    workflow.add_edge(START, "analyze")
    workflow.add_edge("analyze", "call_llm")
    workflow.add_conditional_edges(
        "call_llm",
        should_continue,
        {
            "execute_tools": "execute_tools",
            "end": END
        }
    )
    workflow.add_edge("execute_tools", "call_llm")  # Loop back for final response

    # Add memory
    memory = MemorySaver()

    # Compile the graph
    app = workflow.compile(checkpointer=memory)

    return app


# ============================================================================
# Main Agent Interface
# ============================================================================

class OrionMCPAgent:
    """High-level interface for the Orion MCP AI Agent"""

    def __init__(self, mcp_server_url: str = "http://localhost:3030"):
        global mcp_client
        mcp_client = MCPHTTPClient(mcp_server_url)
        self.app = create_agent()
        self.config = {"configurable": {"thread_id": "orion_mcp_analysis"}}

    async def query(self, user_input: str) -> str:
        """
        Send a query to the agent

        Args:
            user_input: Natural language query

        Returns:
            Agent's response
        """
        # Create initial state
        initial_state = {
            "messages": [HumanMessage(content=user_input)],
            "query_results": {},
            "metrics_history": [],
            "comparison_data": None,
            "current_task": "",
            "error": None
        }

        # Run the agent
        result = await self.app.ainvoke(initial_state, self.config)

        # Extract the final response
        messages = result["messages"]
        for message in reversed(messages):
            if isinstance(message, AIMessage) and not hasattr(message, "tool_calls"):
                return message.content
            elif isinstance(message, AIMessage) and message.content:
                return message.content

        return "No response generated"

    async def stream_query(self, user_input: str):
        """
        Stream responses from the agent

        Args:
            user_input: Natural language query

        Yields:
            Chunks of the response
        """
        initial_state = {
            "messages": [HumanMessage(content=user_input)],
            "query_results": {},
            "metrics_history": [],
            "comparison_data": None,
            "current_task": "",
            "error": None
        }

        async for event in self.app.astream(initial_state, self.config):
            for node_name, node_output in event.items():
                if "messages" in node_output:
                    last_message = node_output["messages"][-1]
                    if isinstance(last_message, AIMessage) and last_message.content:
                        yield {
                            "node": node_name,
                            "content": last_message.content,
                            "type": "ai_message"
                        }

    async def close(self):
        """Cleanup resources"""
        await mcp_client.close()


# ============================================================================
# CLI Interface
# ============================================================================

async def main():
    """Interactive CLI for the Orion MCP Agent"""
    import sys

    # Check environment
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY not set", file=sys.stderr)
        print("Set it with: export OPENAI_API_KEY=your-key", file=sys.stderr)
        sys.exit(1)

    # MCP Server URL
    mcp_url = os.getenv("MCP_SERVER_URL", "http://localhost:3030")

    print("="*80)
    print("Orion MCP AI Agent")
    print("="*80)
    print(f"MCP Server: {mcp_url}")
    print(f"Model: {os.getenv('MODEL', 'gpt-4o-mini')}")
    print()
    print("Commands:")
    print("  Type your question about OpenShift metrics")
    print("  'quit' or 'exit' to exit")
    print()
    print("Examples:")
    print("  - Query metrics for UUID 6ccd2597-7e9d-41b8-83d5-e2e79e51020a")
    print("  - Compare UUIDs 25e4439e-a477-4086-b0aa-1f3b833e52e7 and 6ccd2597-7e9d-41b8-83d5-e2e79e51020a")
    print("  - List available kube-burner indices")
    print("="*80)
    print()

    # Create agent
    agent = OrionMCPAgent(mcp_url)

    try:
        while True:
            # Get user input
            user_input = input("You: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ["quit", "exit"]:
                print("Goodbye!")
                break

            # Query the agent
            print("\nAgent: ", end="", flush=True)

            try:
                response = await agent.query(user_input)
                print(response)
            except Exception as e:
                print(f"Error: {e}", file=sys.stderr)

            print()

    finally:
        await agent.close()


if __name__ == "__main__":
    asyncio.run(main())
