# Orion MCP Client - Files Index

Complete index of all Python and Shell scripts with clear naming conventions.

## 📂 File Naming Convention

- **`.py`** - Python scripts
- **`.sh`** - Shell scripts
- **`test_*.py`** - Test scripts
- **`start_*.sh`** - Startup scripts
- **`es_*`** - Elasticsearch-related scripts

---

## 🚀 Core MCP Components

### MCP Servers

| File | Description | Purpose |
|------|-------------|---------|
| `orion_mcp_server.py` | Main Orion MCP Server | Provides OpenSearch query tools via MCP protocol |
| `es_uuid_metrics_mcp_server.py` | UUID Metrics MCP Server | Specialized server for UUID-based metric queries |

### MCP Clients

| File | Description | Purpose |
|------|-------------|---------|
| `orion_mcp_client_chat.py` | Orion Chat Client (Web UI) | FastAPI-based chat interface with streaming |
| `uuid_mcp_client.py` | UUID Metrics CLI Client | Command-line client for UUID MCP server |

### AI Agents

| File | Description | Purpose |
|------|-------------|---------|
| `orion_mcp_agent.py` | Orion MCP AI Agent | LangGraph-based AI agent for metrics analysis |
| `orion_mcp_http_server.py` | MCP HTTP Server | FastAPI wrapper for HTTP MCP integration |

### Direct Elasticsearch Query

| File | Description | Purpose |
|------|-------------|---------|
| `es_direct_query.py` | Direct ES Query Script | Query Elasticsearch directly without MCP server |

---

## 🔧 Shell Scripts

### Startup Scripts

| File | Description | Usage |
|------|-------------|-------|
| `start_orion_chat.sh` | Start Orion Chat Client | Launch web UI at http://localhost:8082 |
| `start_uuid_mcp.sh` | Start UUID MCP Server | Launch UUID metrics MCP server |
| `start_orion_mcp_agent.sh` | Start Orion MCP AI Agent | Launch LangGraph AI agent |

### Testing Scripts

| File | Description | Purpose |
|------|-------------|---------|
| `es_find_indices.sh` | Find ES Indices | Discover available Elasticsearch indices |
| `test_es_connection.sh` | Test ES Connection | Verify Elasticsearch connectivity |
| `test_intlab_es.sh` | Test Internal Lab ES | Test Internal Lab OpenSearch cluster |
| `test_uuid_search.sh` | Test UUID Search | Test UUID search functionality |

---

## 🧪 Test Scripts (Python)

### Core Tests

| File | Description | Tests |
|------|-------------|-------|
| `test_uuid_mcp.py` | UUID MCP Server Test | Tests all 5 UUID MCP server tools |
| `test_orion_mcp.py` | Orion MCP Test | Tests main Orion MCP server |

### Feature Tests

| File | Description | Tests |
|------|-------------|-------|
| `test_credentials.py` | Credential Masking Test | Verifies credential masking in responses |
| `test_parameters.py` | Parameter Wrapping Test | Tests parameter validation |
| `test_uuid_basic.py` | Basic UUID Lookup | Simple UUID lookup test |
| `test_uuid_real.py` | Real UUID Test | Tests with real UUID data |

---

## 📚 Utility Scripts

| File | Description | Purpose |
|------|-------------|---------|
| `orion_examples.py` | Advanced Examples | Advanced usage examples for Orion MCP |
| `uuid_index_finder.py` | UUID Index Finder | Find which index contains a UUID |

---

## 📖 Documentation Files

### README Files

| File | Description |
|------|-------------|
| `README.md` | Main project documentation |
| `QUICKSTART.md` | Quick start guide |
| `UUID_MCP_SERVER_README.md` | UUID MCP Server documentation |
| `QUERY_ES_METRICS_README.md` | Direct ES query script guide |
| `UUID_COMPARISON_SUMMARY.md` | UUID comparison results summary |
| `ORION_MCP_AGENT_README.md` | Orion MCP AI Agent documentation |
| `FILES_INDEX.md` | This file - complete file index |

### Configuration Guides

| File | Description |
|------|-------------|
| `LLM_CONFIG_GUIDE.md` | LLM configuration instructions |
| `OPENSEARCH_CLUSTER_SETUP.md` | OpenSearch cluster setup |

---

## 🎯 Usage Quick Reference

### Start Services

```bash
# Start Orion Chat UI
./start_orion_chat.sh

# Start UUID MCP Server
export ES_SERVER='https://user:pass@host'
./start_uuid_mcp.sh
```

### Direct Elasticsearch Queries

```bash
# Using Direct Query Script (Recommended)
export ES_SERVER='https://user:pass@host'

# List indices
python3 es_direct_query.py list-indices --filter kube

# Search UUID
python3 es_direct_query.py search <uuid> --index "*"

# Get metrics with statistics
python3 es_direct_query.py metrics <uuid> --index "*"

# Compare UUIDs
python3 es_direct_query.py compare uuid1 uuid2 uuid3 --index "*"
```

### Using UUID MCP Client

```bash
# Interactive mode
python3 uuid_mcp_client.py

# CLI mode
export ES_SERVER='https://user:pass@host'
python3 uuid_mcp_client.py search <uuid>
python3 uuid_mcp_client.py metrics <uuid>
python3 uuid_mcp_client.py compare uuid1,uuid2,uuid3
python3 uuid_mcp_client.py indices kube
```

---

## 🗂️ File Organization

```
orion_mcp_client/
├── Core MCP Servers
│   ├── orion_mcp_server.py
│   └── es_uuid_metrics_mcp_server.py
│
├── MCP Clients
│   ├── orion_mcp_client_chat.py (Web UI)
│   └── uuid_mcp_client.py (CLI)
│
├── AI Agents
│   ├── orion_mcp_agent.py (LangGraph AI Agent)
│   └── orion_mcp_http_server.py (FastAPI HTTP Server)
│
├── Direct ES Query
│   └── es_direct_query.py
│
├── Startup Scripts
│   ├── start_orion_chat.sh
│   ├── start_uuid_mcp.sh
│   └── start_orion_mcp_agent.sh
│
├── Test Scripts (Shell)
│   ├── es_find_indices.sh
│   ├── test_es_connection.sh
│   ├── test_intlab_es.sh
│   └── test_uuid_search.sh
│
├── Test Scripts (Python)
│   ├── test_uuid_mcp.py
│   ├── test_orion_mcp.py
│   ├── test_credentials.py
│   ├── test_parameters.py
│   ├── test_uuid_basic.py
│   └── test_uuid_real.py
│
├── Utilities
│   ├── orion_examples.py
│   └── uuid_index_finder.py
│
└── Documentation
    ├── README.md
    ├── QUICKSTART.md
    ├── UUID_MCP_SERVER_README.md
    ├── QUERY_ES_METRICS_README.md
    ├── UUID_COMPARISON_SUMMARY.md
    ├── ORION_MCP_AGENT_README.md
    ├── LLM_CONFIG_GUIDE.md
    ├── OPENSEARCH_CLUSTER_SETUP.md
    └── FILES_INDEX.md
```

---

## 🔍 Find Files by Purpose

### Need to query Elasticsearch?
- **Quick queries**: `es_direct_query.py` (direct, fast)
- **AI integration**: `uuid_mcp_client.py` + `es_uuid_metrics_mcp_server.py`
- **Web UI**: `orion_mcp_client_chat.py` + `orion_mcp_server.py`

### Need to test?
- **UUID search**: `test_uuid_mcp.py`
- **Orion MCP**: `test_orion_mcp.py`
- **ES connection**: `test_es_connection.sh`

### Need to find data?
- **Find indices**: `es_find_indices.sh` or `es_direct_query.py list-indices`
- **Find UUID index**: `uuid_index_finder.py`

### Need examples?
- **Advanced usage**: `orion_examples.py`
- **Quick start**: `QUICKSTART.md`

---

## 📝 Recent Changes

**2026-02-21:**
- ✅ Renamed `uuid_metrics_mcp_server.py` → `es_uuid_metrics_mcp_server.py`
- ✅ Renamed `uuid_mcp_cli.py` → `uuid_mcp_client.py`
- ✅ Renamed `query_es_metrics.py` → `es_direct_query.py`
- ✅ Kept `orion_mcp_client_chat.py` (unchanged)
- ✅ Updated all references in related files
- ✅ Created this index file

---

## 💡 Tips

1. **Quick ES queries** → Use `es_direct_query.py` (no MCP server needed)
2. **AI-powered queries** → Use MCP servers + clients
3. **Web interface** → Use `start_orion_chat.sh`
4. **Debugging** → Check test scripts for examples
5. **Documentation** → Start with `QUICKSTART.md`

---

## 🔗 Related Files

- `.env` - Environment configuration (credentials, API keys)
- `requirements.txt` - Python dependencies
- `venv/` - Python virtual environment
- `claude-install.sh` - Claude Code installation script

---

Last Updated: 2026-02-21
