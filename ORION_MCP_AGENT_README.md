# Orion MCP AI Agent

An intelligent AI agent built with **LangGraph 0.6+** that integrates with the Orion MCP Server via **HTTP streaming** to query, analyze, and compare OpenShift performance metrics.

## Features

✅ **LangGraph StateGraph Architecture** - Modern agent framework (v0.6+)
✅ **HTTP MCP Integration** - Uses streamable HTTP (not stdio)
✅ **Natural Language Interface** - Ask questions in plain English
✅ **UUID Query & Analysis** - Search metrics by test run UUID
✅ **Multi-UUID Comparison** - Compare metrics across test runs
✅ **Historical Analysis** - Track metrics over time
✅ **Persistent Memory** - Maintains conversation context
✅ **Tool Calling** - Automatic tool selection based on query

## Architecture

```
User Query
    ↓
LangGraph Agent (StateGraph)
    ↓
    ├── analyze_query (Node)
    ├── call_llm (Node with Tools)
    ├── execute_tools (ToolNode)
    └── should_continue (Conditional)
    ↓
HTTP MCP Client
    ↓
Orion MCP HTTP Server (FastAPI)
    ↓
Orion MCP Server
    ↓
OpenSearch/Elasticsearch
```

## Installation

### 1. Install Dependencies

```bash
pip install langgraph langchain langchain-openai fastapi uvicorn httpx
```

### 2. Configure Environment

```bash
# Required: OpenAI API Key
export OPENAI_API_KEY=sk-your-openai-api-key

# Optional: Use Google AI instead
export OPENAI_API_KEY=your-google-api-key
export BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
export MODEL=gemini-1.5-flash

# Optional: MCP Server URL (default: http://localhost:3030)
export MCP_SERVER_URL=http://localhost:3030

# Optional: Model selection (default: gpt-4o-mini)
export MODEL=gpt-4o-mini
```

### 3. Start the MCP HTTP Server

The agent requires the Orion MCP Server to be running with HTTP support.

**Option A: Start existing Orion MCP Server** (if it already supports HTTP)

```bash
# In the orion-mcp directory
export ES_SERVER='https://user:pass@opensearch.host'
python3 orion_mcp.py
```

**Option B: Start the HTTP wrapper** (if using stdio MCP server)

```bash
export ES_SERVER='https://user:pass@opensearch.host'
export MCP_SERVER_URL=http://localhost:3030
python3 orion_mcp_http_server.py
```

## Usage

### Interactive CLI

Start the agent in interactive mode:

```bash
./start_orion_mcp_agent.sh
```

Or directly:

```bash
export OPENAI_API_KEY=sk-your-key
export MCP_SERVER_URL=http://localhost:3030
python3 orion_mcp_agent.py
```

### Example Queries

```
You: Query metrics for UUID 6ccd2597-7e9d-41b8-83d5-e2e79e51020a

You: Compare UUIDs 25e4439e-a477-4086-b0aa-1f3b833e52e7 and 6ccd2597-7e9d-41b8-83d5-e2e79e51020a

You: List available kube-burner indices

You: What are the CPU metrics for UUID abc123?

You: Compare the performance between test run xyz and test run abc

You: Show me the historical trend for memory usage
```

### Programmatic Usage

```python
import asyncio
from orion_mcp_agent import OrionMCPAgent

async def main():
    # Create agent
    agent = OrionMCPAgent(mcp_server_url="http://localhost:3030")

    # Simple query
    response = await agent.query(
        "Compare UUIDs 25e4439e-a477-4086-b0aa-1f3b833e52e7 and 6ccd2597-7e9d-41b8-83d5-e2e79e51020a"
    )
    print(response)

    # Streaming query
    async for chunk in agent.stream_query("Query metrics for UUID abc123"):
        print(chunk)

    # Cleanup
    await agent.close()

asyncio.run(main())
```

## Agent Components

### 1. State Definition

```python
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add]
    query_results: Dict[str, Any]
    metrics_history: List[Dict[str, Any]]
    comparison_data: Optional[Dict[str, Any]]
    current_task: str
    error: Optional[str]
```

### 2. Available Tools

The agent has access to these tools for querying metrics:

#### `query_uuid_metrics(uuid, index_pattern)`
Query performance metrics for a specific UUID.

**Example:**
```python
result = await query_uuid_metrics(
    uuid="6ccd2597-7e9d-41b8-83d5-e2e79e51020a",
    index_pattern="*"
)
```

#### `compare_uuids(uuid_list, index_pattern)`
Compare metrics across 2-10 UUIDs.

**Example:**
```python
result = await compare_uuids(
    uuid_list=["uuid1", "uuid2", "uuid3"],
    index_pattern="*"
)
```

#### `list_available_indices(filter_pattern)`
List available Elasticsearch indices.

**Example:**
```python
result = await list_available_indices(filter_pattern="kube")
```

#### `get_uuid_specific_metrics(uuid, metric_names, index_pattern)`
Get specific metrics for a UUID.

**Example:**
```python
result = await get_uuid_specific_metrics(
    uuid="abc123",
    metric_names=["containerCPU", "containerMemory"],
    index_pattern="*"
)
```

### 3. Agent Graph

```mermaid
graph TD
    START --> analyze[Analyze Query]
    analyze --> call_llm[Call LLM with Tools]
    call_llm --> should_continue{Has Tool Calls?}
    should_continue -->|Yes| execute_tools[Execute Tools]
    should_continue -->|No| END
    execute_tools --> call_llm
```

The agent uses conditional edges to:
1. Analyze the user query
2. Call the LLM with bound tools
3. Execute any tool calls
4. Loop back for final response
5. End when complete

## MCP HTTP Server

The `orion_mcp_http_server.py` provides REST API endpoints for the MCP server.

### Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/mcp/list_tools` | GET | List available MCP tools |
| `/mcp/call_tool` | POST | Call an MCP tool |
| `/mcp/search/{uuid}` | GET | Search for a UUID |
| `/mcp/compare` | POST | Compare multiple UUIDs |
| `/mcp/indices` | GET | List indices |

### Start HTTP Server

```bash
export ES_SERVER='https://user:pass@host'
python3 orion_mcp_http_server.py
```

Access API docs at: http://localhost:3030/docs

## Configuration

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | Yes | - | OpenAI or Google AI API key |
| `MCP_SERVER_URL` | No | http://localhost:3030 | MCP server URL |
| `MODEL` | No | gpt-4o-mini | LLM model to use |
| `BASE_URL` | No | - | Custom API base URL (for Google AI) |
| `ES_SERVER` | Yes* | - | Elasticsearch server URL (for MCP server) |

*Required for the MCP server, not the agent itself

### LLM Models

**OpenAI (Recommended):**
```bash
export OPENAI_API_KEY=sk-your-key
export MODEL=gpt-4o-mini  # or gpt-4, gpt-4-turbo
```

**Google AI (Gemini):**
```bash
export OPENAI_API_KEY=your-google-api-key
export BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
export MODEL=gemini-1.5-flash  # or gemini-1.5-pro
```

## Advanced Usage

### Custom Agent Configuration

```python
from orion_mcp_agent import create_agent, AgentState
from langgraph.checkpoint.memory import MemorySaver

# Create custom agent with different settings
agent = create_agent()
config = {
    "configurable": {
        "thread_id": "custom_session",
        "temperature": 0.2
    }
}

# Run with custom config
result = await agent.ainvoke(initial_state, config)
```

### Streaming Responses

```python
async def stream_example():
    agent = OrionMCPAgent()

    async for chunk in agent.stream_query("Compare uuid1 and uuid2"):
        print(f"[{chunk['node']}] {chunk['content']}")

    await agent.close()
```

### Historical Analysis

The agent maintains conversation history via LangGraph's `MemorySaver` checkpointer:

```python
# First query
await agent.query("Query metrics for UUID abc123")

# Follow-up query (uses context)
await agent.query("Compare it with UUID xyz789")

# Another follow-up
await agent.query("What about the memory usage?")
```

## Comparison with Other Approaches

| Approach | Speed | Complexity | AI-Powered | History |
|----------|-------|------------|------------|---------|
| **Orion MCP Agent** | Medium | Low | ✅ Yes | ✅ Yes |
| es_direct_query.py | Fast | Very Low | ❌ No | ❌ No |
| uuid_mcp_client.py | Medium | Low | ❌ No | ❌ No |
| orion_mcp_client_chat.py | Medium | Medium | ✅ Yes | ✅ Yes |

**Use Orion MCP Agent when:**
- Natural language interface is preferred
- Complex analysis needed
- Historical context important
- AI-powered insights wanted

**Use es_direct_query.py when:**
- Speed is critical
- Simple queries
- Scripting/automation
- No AI needed

## Troubleshooting

### Agent can't connect to MCP server

```
Error: Connection refused
```

**Solution:** Start the MCP HTTP server first:
```bash
python3 orion_mcp_http_server.py
```

### No OPENAI_API_KEY

```
Error: OPENAI_API_KEY not set
```

**Solution:**
```bash
export OPENAI_API_KEY=sk-your-key
```

### MCP server can't connect to Elasticsearch

```
Error: ES_SERVER not set
```

**Solution:**
```bash
export ES_SERVER='https://user:pass@host'
```

### Tool execution fails

```
Error: Tool execution failed
```

**Check:**
1. MCP server is running
2. ES_SERVER is correct
3. UUID exists in database
4. Index pattern is valid

## Example Session

```
================================================================================
Orion MCP AI Agent
================================================================================
MCP Server: http://localhost:3030
Model: gpt-4o-mini

Commands:
  Type your question about OpenShift metrics
  'quit' or 'exit' to exit

Examples:
  - Query metrics for UUID 6ccd2597-7e9d-41b8-83d5-e2e79e51020a
  - Compare UUIDs 25e4439e-a477-4086-b0aa-1f3b833e52e7 and 6ccd2597-7e9d-41b8-83d5-e2e79e51020a
  - List available kube-burner indices
================================================================================

You: Query metrics for UUID 6ccd2597-7e9d-41b8-83d5-e2e79e51020a

Agent: I found metrics for UUID 6ccd2597-7e9d-41b8-83d5-e2e79e51020a. Here's a summary:

**Cluster Information:**
- Cluster: liqcui-ocp4l2udn-zmj76
- OCP Version: 4.22.0-0.nightly-2025-12-14-165206
- Benchmark: udn-density-pods
- Status: failure
- Platform: AWS
- Execution Date: 2025-12-17T06:14:31Z
- Total Nodes: 30

**Metrics Found:**
The test run collected 1000 documents with 49 unique metric types including:
- containerCPU
- containerMemory
- kubeletMemory
- 99thEtcdDiskWalFsyncDurationSeconds
- nodeCPU-Masters
- And 44 more metrics...

Would you like me to compare this with another UUID or analyze specific metrics?

You: Compare it with UUID 25e4439e-a477-4086-b0aa-1f3b833e52e7

Agent: I've compared the two UUIDs. Here are the key findings:

**UUID 1: 25e4439e-a477-4086-b0aa-1f3b833e52e7**
- Status: SUCCESS ✅
- Cluster: liqcui-oc4l2udn-75rxg
- Execution: 2025-12-17T04:22:15Z

**UUID 2: 6ccd2597-7e9d-41b8-83d5-e2e79e51020a**
- Status: FAILURE ❌
- Cluster: liqcui-ocp4l2udn-zmj76
- Execution: 2025-12-17T06:14:31Z

**Common Metrics:** 10 metrics overlap
- cpu-crio: 1.97e-02 vs 2.23e-02 (+13%)
- kubeletMemory: Similar values
- containerMemory: Varies by container

The failed test run (UUID 2) shows slightly higher resource usage in some areas,
which may have contributed to the failure.

You: quit
Goodbye!
```

## Integration with Other Tools

### Use with es_direct_query.py

```bash
# Quick lookup
python3 es_direct_query.py search uuid1 --json | jq .

# Then analyze with agent
python3 orion_mcp_agent.py
> "Analyze the results for uuid1"
```

### Use with uuid_mcp_client.py

```bash
# Get raw data
python3 uuid_mcp_client.py metrics uuid1 > metrics.json

# Analyze with agent
python3 orion_mcp_agent.py
> "Analyze the metrics in this data: [paste metrics]"
```

## Contributing

To extend the agent with new capabilities:

1. Add new tools in the tools section
2. Update the agent graph if needed
3. Add new nodes for complex workflows
4. Extend the state if new data tracking needed

## License

Same as Orion MCP Client

## Support

For issues or questions, see the main README.md
