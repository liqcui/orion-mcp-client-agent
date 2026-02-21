# Direct Elasticsearch Metrics Query Script

`query_es_metrics.py` - A Python script to query performance metrics directly from Elasticsearch/OpenSearch by UUID, without using the MCP server.

## Features

✅ **Direct Elasticsearch Queries** - No MCP server needed
✅ **UUID Search** - Find all documents for a specific UUID
✅ **Metrics Aggregation** - Calculate statistics (avg, min, max, median)
✅ **UUID Comparison** - Compare metrics across multiple test runs
✅ **Index Discovery** - List and filter available indices
✅ **JSON Output** - Machine-readable output for automation
✅ **Credential Handling** - Automatic parsing from URL

## Installation

```bash
# No additional dependencies required - uses standard library + requests
pip install requests urllib3
```

## Configuration

Set the required environment variables:

```bash
# Required: Elasticsearch server with credentials
export ES_SERVER='https://username:password@opensearch.example.com'

# Optional: Default index pattern (default: *kube-burner*,*ripsaw*,*perf*)
export ES_INDEX='ospst-*,ripsaw-*'
```

## Usage

### 1. Search for a UUID

Find all documents for a specific UUID:

```bash
python3 query_es_metrics.py search 6ccd2597-7e9d-41b8-83d5-e2e79e51020a
```

**Output:**
```
Found 1000 documents for UUID: 6ccd2597-7e9d-41b8-83d5-e2e79e51020a

Metadata:
  Cluster: liqcui-ocp4l2udn-zmj76
  OCP Version: 4.22.0-0.nightly-2025-12-14-165206
  Benchmark: udn-density-pods
  Job Status: failure
  Platform: AWS
  Network: OVNKubernetes
  Execution: 2025-12-17T06:14:31Z

Unique Metrics (49):
  - 99thEtcdDefrag-raw
  - containerCPU
  - containerMemory
  ...
```

**With custom index pattern:**
```bash
python3 query_es_metrics.py search <uuid> --index "ospst-*"
```

**JSON output:**
```bash
python3 query_es_metrics.py search <uuid> --json
```

### 2. Get Aggregated Metrics

Calculate statistics for all metrics of a UUID:

```bash
python3 query_es_metrics.py metrics 6ccd2597-7e9d-41b8-83d5-e2e79e51020a
```

**Output:**
```
UUID: 6ccd2597-7e9d-41b8-83d5-e2e79e51020a
Total Documents: 1000

Metadata:
  uuid: 6ccd2597-7e9d-41b8-83d5-e2e79e51020a
  clusterName: liqcui-ocp4l2udn-zmj76
  ...

Metrics Summary (49 metric types):

containerCPU:
  container:dns              avg=0.311000 (n=1, min=0.311000, max=0.311000)
  container:kube-rbac-proxy  avg=0.017200 (n=23, min=0.009949, max=0.039400)
  ...

containerMemory:
  container:dns              avg=60967424.000000 (n=1, min=60967424.000000, max=60967424.000000)
  container:nbdb             avg=116133888.000000 (n=1, min=116133888.000000, max=116133888.000000)
  ...
```

**JSON output for automation:**
```bash
python3 query_es_metrics.py metrics <uuid> --json > metrics_output.json
```

### 3. Compare Multiple UUIDs

Compare metrics across 2 or more test runs:

```bash
python3 query_es_metrics.py compare \
  25e4439e-a477-4086-b0aa-1f3b833e52e7 \
  95eb6eff-08de-4039-a797-977ac6e0c5a3 \
  6ccd2597-7e9d-41b8-83d5-e2e79e51020a
```

**Output:**
```
Comparing 3 UUIDs...

UUID-1: 25e4439e-a477-4086-b0aa-1f3b833e52e7
  Cluster: liqcui-oc4l2udn-75rxg
  Status: success
  ...

UUID-2: 95eb6eff-08de-4039-a797-977ac6e0c5a3
  ...

UUID-3: 6ccd2597-7e9d-41b8-83d5-e2e79e51020a
  Cluster: liqcui-ocp4l2udn-zmj76
  Status: failure
  ...

Common Metrics: 27

Metric Name                        Mode                      UUID-1      UUID-2      UUID-3
===============================================================================================
containerCPU                       container:dns            2.35e-01         N/A    3.11e-01
containerMemory                    container:dns                 N/A    5.07e+07    6.10e+07
kubeletMemory                      node:ip-10-0-44-51...         N/A    5.30e+08         N/A
...
```

**Compare with custom index:**
```bash
python3 query_es_metrics.py compare uuid1 uuid2 uuid3 --index "ospst-*" --json
```

### 4. List Available Indices

Discover which indices are available:

```bash
# List all indices
python3 query_es_metrics.py list-indices

# Filter by pattern
python3 query_es_metrics.py list-indices --filter kube

# JSON output
python3 query_es_metrics.py list-indices --json
```

**Output:**
```
Total Indices: 94

KUBE-BURNER (94 indices):
  - ospst-ripsaw-kube-burner-000032
  - ospst-ripsaw-kube-burner-000054
  - ospst-ripsaw-kube-burner-000122
  ...
```

## Command Reference

### search

Search for all documents with a specific UUID.

```bash
query_es_metrics.py search <uuid> [--index PATTERN] [--json]
```

**Arguments:**
- `uuid` - UUID to search for (required)
- `--index, -i` - Index pattern to search (optional)
- `--json` - Output as JSON (optional)

**Returns:**
- Document count
- Cluster metadata
- List of unique metric names
- Full documents (if --json)

### metrics

Get aggregated metrics with statistics for a UUID.

```bash
query_es_metrics.py metrics <uuid> [--index PATTERN] [--json]
```

**Arguments:**
- `uuid` - UUID to query (required)
- `--index, -i` - Index pattern to search (optional)
- `--json` - Output as JSON (optional)

**Returns:**
- UUID metadata
- Aggregated metrics with:
  - Average (mean)
  - Minimum value
  - Maximum value
  - Median
  - Sample count

### compare

Compare metrics across multiple UUIDs.

```bash
query_es_metrics.py compare <uuid1> <uuid2> [uuid3 ...] [--index PATTERN] [--json]
```

**Arguments:**
- `uuids` - Space-separated list of UUIDs (2+ required)
- `--index, -i` - Index pattern to search (optional)
- `--json` - Output as JSON (optional)

**Returns:**
- Metadata for each UUID
- Common metrics comparison table
- Side-by-side metric values

### list-indices

List available Elasticsearch indices.

```bash
query_es_metrics.py list-indices [--filter PATTERN] [--json]
```

**Arguments:**
- `--filter, -f` - Filter pattern for index names (optional)
- `--json` - Output as JSON (optional)

**Returns:**
- Categorized list of indices (kube-burner, ripsaw, perf, other)
- Total count

## Advanced Examples

### 1. Export metrics to JSON file

```bash
python3 query_es_metrics.py metrics <uuid> --json > metrics.json
```

### 2. Compare specific index only

```bash
python3 query_es_metrics.py compare uuid1 uuid2 --index "ospst-ripsaw-kube-burner-000122"
```

### 3. Search across all indices

```bash
python3 query_es_metrics.py search <uuid> --index "*"
```

### 4. Find indices for specific test

```bash
python3 query_es_metrics.py list-indices --filter "2026-02"
```

### 5. Automation pipeline

```bash
#!/bin/bash
# Get UUIDs from test results
UUID1="25e4439e-a477-4086-b0aa-1f3b833e52e7"
UUID2="6ccd2597-7e9d-41b8-83d5-e2e79e51020a"

# Export metrics
python3 query_es_metrics.py metrics $UUID1 --json > uuid1_metrics.json
python3 query_es_metrics.py metrics $UUID2 --json > uuid2_metrics.json

# Compare and save
python3 query_es_metrics.py compare $UUID1 $UUID2 --json > comparison.json
```

## Output Formats

### Human-Readable (default)

Formatted tables and summaries for terminal viewing.

### JSON (--json flag)

Machine-readable JSON for:
- Automation scripts
- Data processing pipelines
- Integration with other tools
- Storage and archival

**JSON Structure:**
```json
{
  "uuid": "6ccd2597-7e9d-41b8-83d5-e2e79e51020a",
  "metadata": {
    "clusterName": "liqcui-ocp4l2udn-zmj76",
    "ocpVersion": "4.22.0-0.nightly-2025-12-14-165206",
    ...
  },
  "metrics": {
    "containerCPU": {
      "container:dns": {
        "avg": 0.311,
        "min": 0.311,
        "max": 0.311,
        "median": 0.311,
        "count": 1
      }
    }
  },
  "total_documents": 1000
}
```

## Error Handling

The script handles common errors gracefully:

### ES_SERVER not set
```
Error: ES_SERVER environment variable not set
Example: export ES_SERVER='https://username:password@host:port'
```

### UUID not found
```
Error: UUID not found
uuid: <uuid>
searched_indices: *kube-burner*,*ripsaw*,*perf*
```

### Connection error
```
Error: Connection error
Message: <error details>
```

### HTTP errors
```
Error: HTTP 404
Message: <response text>
```

## Comparison with MCP Client

| Feature | query_es_metrics.py | UUID MCP CLI |
|---------|-------------------|--------------|
| **Setup** | Direct script | Requires MCP server |
| **Dependencies** | requests, urllib3 | mcp SDK |
| **Speed** | Fast (direct) | Slower (subprocess) |
| **Use Case** | Quick queries | Integration with AI |
| **Output** | Text/JSON | Text/JSON |
| **Aggregation** | Built-in stats | Manual |

## Performance Tips

1. **Use specific index patterns** - Faster than wildcards
   ```bash
   --index "ospst-ripsaw-kube-burner-000122"
   ```

2. **Limit result size** - Default is 1000, adjust in code if needed
   ```python
   # In ElasticsearchClient.search_by_uuid()
   size: int = 10000  # Increase limit
   ```

3. **Filter early** - Use --filter for list-indices
   ```bash
   list-indices --filter "2026-02"
   ```

## Troubleshooting

### Password with special characters

If your password contains special characters like `!`, escape them:

```bash
export ES_SERVER='https://user:pass\!word@host'
```

Or use single quotes to prevent shell expansion:
```bash
export ES_SERVER='https://user:pass!word@host'
```

### 401 Unauthorized

Check that credentials are correct:
```bash
echo $ES_SERVER  # Verify credentials
```

### 404 Not Found

The index pattern doesn't match any indices:
```bash
# List available indices first
python3 query_es_metrics.py list-indices --filter kube

# Use correct pattern
python3 query_es_metrics.py search <uuid> --index "ospst-*"
```

### No common metrics in compare

UUIDs are from different test phases or benchmarks. Check metadata:
```bash
python3 query_es_metrics.py search uuid1
python3 query_es_metrics.py search uuid2
```

## Integration Examples

### With jq for JSON processing

```bash
# Extract specific metric
python3 query_es_metrics.py metrics <uuid> --json | \
  jq '.metrics.containerCPU'

# Get metric names
python3 query_es_metrics.py metrics <uuid> --json | \
  jq '.metrics | keys'
```

### With Python for analysis

```python
import subprocess
import json

uuid = "6ccd2597-7e9d-41b8-83d5-e2e79e51020a"
result = subprocess.run(
    ["python3", "query_es_metrics.py", "metrics", uuid, "--json"],
    capture_output=True,
    text=True
)

data = json.loads(result.stdout)
print(f"Total metrics: {len(data['metrics'])}")
```

### CSV export

```bash
# Convert JSON to CSV using jq
python3 query_es_metrics.py metrics <uuid> --json | \
  jq -r '.metrics | to_entries[] | [.key, .value.aggregate.avg] | @csv'
```

## License

Same as Orion MCP Client

## Support

For issues or questions, see the main README.md
