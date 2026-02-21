# UUID Metrics MCP Server

A specialized Model Context Protocol (MCP) server for querying OpenShift performance metrics by UUID from Elasticsearch/OpenSearch.

## Features

### 🔍 **5 Powerful Tools**

1. **search_by_uuid** - Find test run by single UUID
2. **search_multiple_uuids** - Search multiple UUIDs at once
3. **get_uuid_metrics** - Extract specific metrics from a UUID
4. **compare_uuids** - Compare metrics between multiple test runs
5. **list_indices** - Discover available Elasticsearch indices

### ✨ **Key Advantages**

- ✅ Automatic credential handling from ES_SERVER
- ✅ Searches both `uuid` and `uuid.keyword` fields
- ✅ Flexible index pattern matching
- ✅ Clean JSON responses
- ✅ Detailed error messages
- ✅ No hardcoded field mappings needed

## Quick Start

### 1. Install Dependencies

```bash
pip install mcp requests
```

### 2. Set Environment Variables

```bash
# Required: Elasticsearch server with credentials
export ES_SERVER="https://username:password@opensearch.example.com"

# Optional: Custom index pattern (default: *kube-burner*,*ripsaw*,*perf*)
export ES_INDEX_PATTERN="your-index-pattern"
```

### 3. Run the Server

```bash
python3 uuid_metrics_mcp_server.py
```

### 4. Test It

```bash
python3 test_uuid_mcp_server.py
```

## Tool Documentation

### search_by_uuid

Search for a single test run by UUID.

**Parameters:**
- `uuid` (string, required) - UUID to search for
- `index_pattern` (string, optional) - Index pattern to search

**Example:**
```python
await session.call_tool("search_by_uuid", {
    "uuid": "6ccd2597-7e9d-41b8-83d5-e2e79e51020a"
})
```

**Response:**
```json
{
  "uuid": "6ccd2597-7e9d-41b8-83d5-e2e79e51020a",
  "found": 15,
  "documents": [
    {
      "_index": "ospst-kube-burner-2026-02",
      "uuid": "6ccd2597-7e9d-41b8-83d5-e2e79e51020a",
      "timestamp": "2026-02-20T10:30:00Z",
      "ocpVersion": "4.22.0-0.nightly-2026-02-19-072533",
      "jobName": "udn-density-l2-pods",
      "metricName": "podLatencyQuantilesMeasurement",
      "metrics": {...}
    }
  ]
}
```

### search_multiple_uuids

Search for multiple test runs at once.

**Parameters:**
- `uuids` (array of strings, required) - List of UUIDs
- `index_pattern` (string, optional) - Index pattern

**Example:**
```python
await session.call_tool("search_multiple_uuids", {
    "uuids": [
        "uuid1",
        "uuid2",
        "uuid3"
    ]
})
```

**Response:**
```json
{
  "requested": 3,
  "found": 2,
  "missing": ["uuid3"],
  "results": {
    "uuid1": [{...}],
    "uuid2": [{...}]
  }
}
```

### get_uuid_metrics

Extract specific metrics from a test run.

**Parameters:**
- `uuid` (string, required) - UUID to query
- `metric_names` (array, optional) - Specific metrics to extract
- `index_pattern` (string, optional) - Index pattern

**Example:**
```python
await session.call_tool("get_uuid_metrics", {
    "uuid": "6ccd2597-7e9d-41b8-83d5-e2e79e51020a",
    "metric_names": ["P99", "P95", "avg"]
})
```

**Response:**
```json
{
  "uuid": "6ccd2597-7e9d-41b8-83d5-e2e79e51020a",
  "documents": 5,
  "data": [
    {
      "index": "ospst-kube-burner-2026-02",
      "timestamp": "2026-02-20T10:30:00Z",
      "metricName": "podLatency",
      "metrics": {
        "P99": 1500,
        "P95": 1200,
        "avg": 800
      }
    }
  ]
}
```

### compare_uuids

Compare metrics between 2-10 test runs.

**Parameters:**
- `uuids` (array, required) - 2-10 UUIDs to compare
- `index_pattern` (string, optional) - Index pattern

**Example:**
```python
await session.call_tool("compare_uuids", {
    "uuids": ["uuid1", "uuid2"]
})
```

**Response:**
```json
{
  "comparison": {
    "uuid1": {
      "ocpVersion": "4.22.0-nightly-...",
      "benchmark": "udn-density-pods",
      "timestamp": "2026-02-20T10:00:00Z",
      "metrics": {...}
    },
    "uuid2": {
      "ocpVersion": "4.22.0-nightly-...",
      "benchmark": "udn-density-pods",
      "timestamp": "2026-02-19T15:00:00Z",
      "metrics": {...}
    }
  },
  "total_uuids": 2,
  "found_uuids": 2,
  "missing_uuids": []
}
```

### list_indices

Discover available Elasticsearch indices.

**Parameters:**
- `filter` (string, optional) - Filter pattern (e.g., "kube", "perf")

**Example:**
```python
await session.call_tool("list_indices", {
    "filter": "kube"
})
```

**Response:**
```json
{
  "total": 25,
  "filtered": 10,
  "filter": "kube",
  "indices": {
    "kube-burner": [
      "ospst-kube-burner-2026-02",
      "ripsaw-kube-burner-000054"
    ],
    "ripsaw": [],
    "perf": [],
    "other": []
  }
}
```

## Configuration

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| ES_SERVER | Yes | None | Elasticsearch URL with credentials |
| ES_INDEX_PATTERN | No | `*kube-burner*,*ripsaw*,*perf*` | Default index pattern |

### Index Pattern Examples

```bash
# Search all kube-burner indices
export ES_INDEX_PATTERN="*kube-burner*"

# Search specific index
export ES_INDEX_PATTERN="ospst-kube-burner-2026-02"

# Search multiple patterns
export ES_INDEX_PATTERN="ospst-*,ripsaw-*,perf-*"
```

## Integration with Chat Client

Add this server to your MCP configuration:

```json
{
  "mcpServers": {
    "uuid-metrics": {
      "command": "python3",
      "args": ["/path/to/uuid_metrics_mcp_server.py"],
      "env": {
        "ES_SERVER": "https://username:password@opensearch.example.com",
        "ES_INDEX_PATTERN": "*kube-burner*"
      }
    }
  }
}
```

Then the chat client will have access to all UUID search tools!

## Troubleshooting

### 404 Error

```json
{"error": "HTTP 404"}
```

**Solution:** Your index pattern doesn't match any indices.

1. Use `list_indices` tool to see available indices
2. Update `ES_INDEX_PATTERN` environment variable
3. Restart the server

### UUID Not Found

```json
{"error": "UUID not found"}
```

**Possible causes:**
1. UUID doesn't exist in the database
2. Searching wrong index pattern
3. UUID is in a different Elasticsearch cluster

**Solution:** Use `list_indices` first, then try different index patterns.

### Connection Error

```json
{"error": "Connection error"}
```

**Check:**
1. ES_SERVER URL is correct
2. Credentials are valid
3. Network connectivity to Elasticsearch

## Example Usage

```python
# Complete example workflow
async def analyze_test_runs():
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # 1. List available indices
            result = await session.call_tool("list_indices", {})
            print("Available indices:", result)

            # 2. Search for test runs
            result = await session.call_tool("search_multiple_uuids", {
                "uuids": [
                    "6ccd2597-7e9d-41b8-83d5-e2e79e51020a",
                    "95eb6eff-08de-4039-a797-977ac6e0c5a3"
                ]
            })
            print("Found UUIDs:", result)

            # 3. Get metrics
            result = await session.call_tool("get_uuid_metrics", {
                "uuid": "6ccd2597-7e9d-41b8-83d5-e2e79e51020a",
                "metric_names": ["P99", "P95", "avg"]
            })
            print("Metrics:", result)

            # 4. Compare test runs
            result = await session.call_tool("compare_uuids", {
                "uuids": [
                    "6ccd2597-7e9d-41b8-83d5-e2e79e51020a",
                    "95eb6eff-08de-4039-a797-977ac6e0c5a3"
                ]
            })
            print("Comparison:", result)
```

## Architecture

```
User Query
    ↓
MCP Client
    ↓
UUID Metrics MCP Server
    ↓
Elasticsearch Client
    ↓
OpenSearch/Elasticsearch
    ↓
Test Run Data (with UUID)
```

## Advantages Over Generic Tools

✅ **Specialized for UUID search** - Optimized queries
✅ **Handles both field types** - Searches `uuid` and `uuid.keyword`
✅ **Automatic credential parsing** - From ES_SERVER URL
✅ **Index discovery** - Helps find correct index
✅ **Structured responses** - Easy to parse JSON
✅ **Error handling** - Clear error messages
✅ **Comparison tools** - Built-in comparison logic

## License

Same as Orion MCP Client

## Support

For issues or questions, see the main README.md
