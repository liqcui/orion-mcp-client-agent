# Quick Start Guide - Orion MCP Client with Field Mapping Fix

Get up and running with the Orion MCP Client and fix the common "No data" issue in 5 minutes!

---

## 🚀 Prerequisites

- Python 3.11+
- Access to OpenSearch cluster with performance data
- Google AI or OpenAI API key

---

## Step 0: Discover Your Data (IMPORTANT!)

**Before anything else**, find out what data exists in your OpenSearch cluster:

```bash
cd /Users/liqcui/goproject/github.com/liqcui/orion_mcp_client

# Set your OpenSearch URL
export ES_SERVER="https://your-opensearch-server:9200"

# Run discovery script
./test_es_data.sh
```

**What to look for:**

```
[Test 3] Finding available OpenShift versions...
Found versions:
  4.22.0-0.nightly-2026-02-08-124411 (1018 documents)  ← Use these exact strings!
  4.21.0-0.nightly-2026-01-22-192129 (905 documents)

[Test 4] Finding available configurations...
Found configurations (field: benchmark.keyword):  ← Field name is "benchmark"
  cluster-density-v2 (2345 documents)
```

✅ **Save these values** - you'll need them!

⚠️ **If you see "ocpVersion.keyword" instead of "version.keyword"**, the chat client will handle this automatically in Step 2.

## Step 1: Configure Environment

Create a `.env` file:

```bash
cd /Users/liqcui/goproject/github.com/liqcui/orion_mcp_client
cp .env.example .env
nano .env
```

**Minimum required configuration:**

```bash
# LLM API Key (Google Gemini recommended)
OPENAI_API_KEY=your-google-ai-api-key
USE_GOOGLE_NATIVE=true
MODEL=gemini-1.5-flash

# OpenSearch URL (enables automatic field mapping)
ES_SERVER=https://your-opensearch-server:9200
```

That's it! The `ES_SERVER` line automatically enables custom tools with field mapping.

## Step 2: Install Dependencies (if needed)

```bash
cd /Users/liqcui/goproject/github.com/liqcui/orion_mcp_client
pip install -r requirements.txt
```

## Step 3: Start the Chat Client

```bash
python3 orion_mcp_client_chat.py
```

You should see:
```
INFO:__main__:Custom tools enabled with ES_SERVER: https://...
INFO:__main__:Added 3 custom tools with field mapping
```

## Step 4: Open the Web UI

Open your browser to:
```
http://localhost:8082
```

Or alternatively:
```
http://localhost:8082/ui
```

That's it! The web UI is served directly by the FastAPI server.

## Try These Example Queries

Once the UI is open, try asking:

### Regression Detection
- "Check for regressions in OpenShift 4.19 over the last 30 days"
- "Has networking performance regressed in version 4.20?"

### Performance Comparison
- "Compare performance between OpenShift 4.18, 4.19, and 4.20 for podReadyLatency_P99"
- "Show me the performance trends across versions"

### Metrics Exploration
- "What metrics are available for small-scale-udn-l3.yaml?"
- "List all available Orion configurations"

### PR Analysis
- "Analyze the performance impact of PR #2841 in openshift/ovn-kubernetes on version 4.20"

### Correlation Analysis
- "Show correlation between podReadyLatency_P99 and ovnCPU_avg for version 4.19"

## Architecture Overview

```
┌─────────────────┐
│   Web Browser   │
│   (Chat UI)     │
└────────┬────────┘
         │ HTTP/SSE
         ▼
┌─────────────────┐
│  FastAPI Server │
│  (Port 8082)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  LangGraph      │
│  Agent + LLM    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  MCP Tools      │
│  (LangChain)    │
└────────┬────────┘
         │ Streamable HTTP
         ▼
┌─────────────────┐
│  Orion MCP      │
│  Server (3030)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Orion Library  │
│  + OpenSearch   │
└─────────────────┘
```

## Troubleshooting

### "Failed to connect to MCP server"

**Check if the server is running:**
```bash
curl http://localhost:3030/health
```

If not running, start it:
```bash
cd /Users/liqcui/goproject/github.com/liqcui/orion-mcp
export ES_SERVER="https://your-opensearch-url"
python3 orion_mcp.py
```

### "API key not configured"

Edit your `.env` file and set a valid `OPENAI_API_KEY`

### "Module not found" errors

Install dependencies:
```bash
source venv/bin/activate
pip install -r requirements.txt
```

### Web UI doesn't load

Make sure the chat server is running and accessible:
```bash
curl http://localhost:8082/api/mcp/health
```

If the server is running but UI won't load, check the browser console for errors.

### LLM responses are slow

1. Use a faster model (edit `orion_mcp_client_chat.py` line 377):
   ```python
   model="gpt-3.5-turbo"  # or "gemini-2.0-flash-exp"
   ```

2. Reduce temperature (line 379):
   ```python
   temperature=0.0
   ```

## API Endpoints

### Health Check
```bash
curl http://localhost:8082/api/mcp/health
```

### List Available Tools
```bash
curl http://localhost:8082/api/tools
```

### Direct Tool Call
```bash
curl -X POST http://localhost:8082/api/tools/get_orion_configs \
  -H "Content-Type: application/json" \
  -d '{}'
```

### Chat (Streaming)
```bash
curl -X POST http://localhost:8082/chat/stream \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Check for regressions in OpenShift 4.19",
    "conversation_id": "my-session"
  }'
```

## Next Steps

- Read the full [CHAT_CLIENT_README.md](CHAT_CLIENT_README.md) for advanced features
- Explore the [Orion MCP documentation](https://github.com/liqcui/orion-mcp)
- Customize the system prompt for your use case
- Integrate with your CI/CD pipeline via the REST API

## Support

- Chat Client Issues: Check [CHAT_CLIENT_README.md](CHAT_CLIENT_README.md)
- MCP Server Issues: See [Orion MCP repo](https://github.com/liqcui/orion-mcp)
- LangGraph: [LangGraph docs](https://langchain-ai.github.io/langgraph/)

---

**Happy analyzing! 🚀**
