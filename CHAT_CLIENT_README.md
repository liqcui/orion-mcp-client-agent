# Orion MCP Chat Client

An AI-powered chat interface for interacting with the Orion MCP server to perform OpenShift performance analysis through natural language conversations.

## Features

- **Natural Language Queries**: Ask questions about OpenShift performance in plain English
- **LLM-Powered Analysis**: Uses LangGraph and OpenAI-compatible LLMs to interpret queries and call appropriate MCP tools
- **Interactive Web UI**: Beautiful, modern chat interface
- **Streaming Responses**: Real-time streaming of AI responses
- **Tool Integration**: Automatically calls Orion MCP tools based on your questions
- **Context Retention**: Maintains conversation history for follow-up questions

## Architecture

```
User Question
    ↓
Web UI (HTML/JavaScript)
    ↓
FastAPI Backend (orion_mcp_client_chat.py)
    ↓
LangGraph Agent (with ChatOpenAI)
    ↓
MCP Tools (wrapped as LangChain tools)
    ↓
Orion MCP Server (streamable HTTP)
    ↓
Orion Library → OpenSearch
```

## Prerequisites

1. **Orion MCP Server running** at `http://localhost:3030`
2. **Python 3.11+**
3. **OpenAI-compatible API** (OpenAI, Azure OpenAI, or compatible endpoint)

## Installation

### 1. Install Dependencies

```bash
cd /Users/liqcui/goproject/github.com/liqcui/orion_mcp_client
source venv/bin/activate
pip install -r orion_mcp_client_chat_requirements.txt
```

### 2. Configure Environment Variables

Create a `.env` file in the `orion_mcp_client` directory:

```bash
# For OpenAI
OPENAI_API_KEY=sk-your-api-key-here
BASE_URL=https://api.openai.com/v1

# For Azure OpenAI
# OPENAI_API_KEY=your-azure-key
# BASE_URL=https://your-resource.openai.azure.com/openai/deployments/your-deployment

# For other compatible endpoints (e.g., local LLM)
# OPENAI_API_KEY=dummy-key
# BASE_URL=http://localhost:1234/v1
```

### 3. Start the Orion MCP Server

In a separate terminal:

```bash
cd /Users/liqcui/goproject/github.com/liqcui/orion-mcp
export ES_SERVER="https://your-opensearch-url"
python3 orion_mcp.py
```

The server should start on `http://0.0.0.0:3030`

### 4. Start the Chat Client

```bash
cd /Users/liqcui/goproject/github.com/liqcui/orion_mcp_client
source venv/bin/activate
python3 orion_mcp_client_chat.py
```

The chat server will start on `http://0.0.0.0:8082`

### 5. Open the Web UI

Open your browser and navigate to:
```
http://localhost:8082
```

Or alternatively:
```
http://localhost:8082/ui
```

The web UI is served directly by the FastAPI server - no separate HTTP server needed!

## Usage

### Example Queries

The chat client understands natural language questions like:

**Regression Detection:**
```
Check for regressions in OpenShift 4.19 over the last 30 days
Has networking performance regressed in version 4.20?
Are there any performance issues in the latest nightly build?
```

**Performance Comparison:**
```
Compare performance between OpenShift 4.18, 4.19, and 4.20
Show me podReadyLatency_P99 trends across versions
What's the difference in performance between 4.19 and 4.20?
```

**Metrics Analysis:**
```
What metrics are available for small-scale-udn-l3.yaml?
Show me all available Orion configurations
Get metrics for the cluster density configuration
```

**PR Analysis:**
```
Analyze the performance impact of PR #2841 in ovn-kubernetes
Did PR #1234 cause any regressions in version 4.20?
```

**Correlation Analysis:**
```
Show correlation between podReadyLatency_P99 and ovnCPU_avg
Are CPU usage and latency correlated in version 4.19?
```

### API Endpoints

The chat client also provides REST API endpoints:

#### Health Check
```bash
curl http://localhost:8082/api/mcp/health
```

#### List Available Tools
```bash
curl http://localhost:8082/api/tools
```

#### Direct Tool Call
```bash
curl -X POST http://localhost:8082/api/tools/get_orion_configs \
  -H "Content-Type: application/json" \
  -d '{}'
```

#### Chat (Streaming)
```bash
curl -X POST http://localhost:8082/chat/stream \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Check for regressions in OpenShift 4.19",
    "conversation_id": "test-session"
  }'
```

#### Chat (Non-Streaming)
```bash
curl -X POST http://localhost:8082/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What configs are available?",
    "conversation_id": "test-session"
  }'
```

## Configuration

### Changing the LLM Model

Edit `orion_mcp_client_chat.py` line 376-381:

```python
self.llm = ChatOpenAI(
    model="gpt-4",  # or "gpt-3.5-turbo", "gpt-4-turbo", etc.
    base_url=base_url,
    api_key=api_key,
    temperature=0.1,
    streaming=True
)
```

### Customizing the System Prompt

The default system prompt is defined in `ChatBot.__init__()`. You can:

1. **Modify the default** in the code (line 323)
2. **Override per conversation** via API:

```bash
curl -X POST http://localhost:8082/api/system-prompt \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": "my-session",
    "system_prompt": "You are a helpful assistant focused on networking performance..."
  }'
```

3. **Reset to default:**

```bash
curl -X DELETE http://localhost:8082/api/system-prompt/my-session
```

### Changing the MCP Server URL

Edit the `MCPClient` initialization in `orion_mcp_client_chat.py` line 533:

```python
mcp_client = MCPClient("http://your-server:3030")
```

Or modify the `__init__` default parameter (line 100).

## How It Works

1. **User asks a question** in the web UI
2. **Web UI sends** the message to the FastAPI backend via Server-Sent Events (SSE)
3. **LangGraph agent** processes the question using the LLM
4. **LLM determines** which MCP tools to call based on the question
5. **MCP tools are called** via the streamable HTTP client
6. **Results are returned** to the LLM for interpretation
7. **LLM generates** a natural language response
8. **Response streams** back to the web UI in real-time

## Troubleshooting

### Chat client can't connect to MCP server

**Error:** `Failed to connect to MCP server`

**Solution:**
1. Verify the Orion MCP server is running:
   ```bash
   curl http://localhost:3030/health
   ```
2. Check the MCP server URL in `orion_mcp_client_chat.py`
3. Ensure the `ES_SERVER` environment variable is set on the MCP server

### LLM responses are slow or timeout

**Solution:**
1. Use a faster model (e.g., `gpt-3.5-turbo` instead of `gpt-4`)
2. Reduce the `temperature` parameter
3. Ensure your API endpoint is responsive

### Web UI shows connection errors

**Solution:**
1. Check browser console for CORS errors
2. Ensure the chat server is running on `http://localhost:8082`
3. Verify the `API_BASE` URL in the HTML file matches your server

### Tools return errors or empty responses

**Solution:**
1. Check the Orion MCP server logs
2. Verify the OpenSearch/Elasticsearch data source is accessible
3. Use the `/api/tools` endpoint to verify tool availability
4. Test tools directly via `/api/tools/{tool_name}` endpoint

## Development

### Running with Auto-Reload

```bash
python3 orion_mcp_client_chat.py
# or
uvicorn orion_mcp_client_chat:app --reload --host 0.0.0.0 --port 8082
```

### Viewing Logs

The application uses Python's logging module. Adjust the log level in the code:

```python
logging.basicConfig(level=logging.DEBUG)  # More verbose
```

### Adding Custom Tools

To add custom LangChain tools that aren't from the MCP server:

```python
from langchain.tools import tool

@tool
def custom_analysis(query: str) -> str:
    """Perform custom analysis"""
    # Your logic here
    return result

# In ChatBot.__init__, add to tools list:
self.llm = ChatOpenAI(...)
custom_tools = [custom_analysis]
all_tools = self.mcp_client.langchain_tools + custom_tools
```

## Architecture Details

### MCPClient Class

- Manages connection to the Orion MCP server
- Discovers available tools dynamically
- Wraps MCP tools as LangChain tools
- Handles parameter formatting and response parsing

### ChatBot Class

- Uses LangGraph's `create_react_agent` for tool calling
- Maintains conversation memory via `MemorySaver`
- Supports custom system prompts per conversation
- Streams responses in real-time

### API Design

- **RESTful endpoints** for direct tool calls
- **Server-Sent Events (SSE)** for streaming chat
- **CORS enabled** for browser access
- **Pydantic models** for request/response validation

## License

This project follows the same license as the Orion MCP Server.

## Support

For issues related to:
- **The chat client**: Check this README and server logs
- **The MCP server**: See the [Orion MCP repository](https://github.com/liqcui/orion-mcp)
- **LangGraph**: See [LangGraph documentation](https://langchain-ai.github.io/langgraph/)
