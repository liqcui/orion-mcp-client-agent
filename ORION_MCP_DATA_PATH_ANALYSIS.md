# Orion MCP Data Path Analysis

## Overview

The orion-mcp server provides performance regression analysis tools using the cloud-bulldozer/orion library. It queries OpenSearch/Elasticsearch for performance metrics.

## Architecture

```
User/Client
    ↓
orion_mcp.py (FastMCP Server on port 3030)
    ↓
utils/utils.py (Helper functions)
    ↓
Orion CLI Tool (podman or native)
    ↓
OpenSearch/Elasticsearch (ES_SERVER)
    ↓
Performance Metrics Data
```

## Available MCP Tools

Based on code analysis, orion_mcp.py provides these tools:

### 1. **get_release_date**
- **Purpose**: Get OCP release dates
- **Parameters**: `version` (e.g., "4.20")
- **Returns**: Release date string
- **Example**: "2025-10-23" for version 4.20

### 2. **get_orion_configs**
- **Purpose**: List available Orion configuration files
- **Returns**: List of config filenames
- **Example**: ["small-scale-udn-l3.yaml", "trt-external-payload-cluster-density.yaml", ...]

### 3. **get_orion_metrics**
- **Purpose**: Get available metrics for a specific config
- **Parameters**: `config` (filename)
- **Returns**: Dictionary of config → metric names
- **Example**: 
  ```json
  {
    "/orion/examples/small-scale-udn-l3.yaml": [
      "podReadyLatency_P99",
      "ovnCPU_avg",
      ...
    ]
  }
  ```

### 4. **openshift_report_on** ⭐ Main Performance Analysis Tool
- **Purpose**: Run performance regression analysis
- **Parameters**:
  - `versions`: Comma-separated versions (e.g., "4.19,4.20")
  - `lookback`: Days to look back (default: "15")
  - `since`: Start date (optional)
  - `metric`: Metric to analyze (default: "podReadyLatency_P99")
  - `config`: Config file (default: "small-scale-udn-l3.yaml")
  - `options`: Output format ("image", "json", "both", "json:fieldName")
- **Returns**: Image or JSON data with performance analysis

### 5. **openshift_report_on_pr**
- **Purpose**: Analyze PR performance impact
- **Parameters**: `version`, `lookback`, `organization`, `repository`, `pull_request`
- **Returns**: JSON with PR-specific performance metrics

### 6. **has_openshift_regressed**
- **Purpose**: Check for performance regressions
- **Parameters**: `version`, `lookback`
- **Returns**: Regression detection results (uses EDivisive algorithm)

### 7. **has_networking_regressed**
- **Purpose**: Check for networking-specific regressions
- **Parameters**: `version`, `lookback`
- **Returns**: Networking regression detection results

### 8. **metrics_correlation**
- **Purpose**: Analyze correlation between two metrics
- **Parameters**: `metric1`, `metric2`, `config`, `version`, `lookback`
- **Returns**: Correlation plot (image)

### 9. **has_nightly_regressed**
- **Purpose**: Detect regressions in nightly builds
- **Parameters**: `nightly_version`, `previous_nightly`, `lookback`, `configs`
- **Returns**: Nightly build regression analysis

## Data Path Flow

### How orion_mcp Queries Metrics:

```
1. Client calls openshift_report_on(versions="4.20", metric="podReadyLatency_P99")
   ↓
2. orion_mcp.py calls run_orion() in utils/utils.py
   ↓
3. run_orion() executes Orion CLI:
   Command: orion --lookback 15d --hunter-analyze --config /orion/examples/small-scale-udn-l3.yaml -o json
   Environment:
     - ES_SERVER: OpenSearch URL
     - version: 4.20
     - es_metadata_index: perf_scale_ci*
     - es_benchmark_index: ripsaw-kube-burner-*
   ↓
4. Orion CLI queries OpenSearch using:
   - Metadata index: perf_scale_ci* (cluster info, OCP version, benchmark)
   - Benchmark index: ripsaw-kube-burner-* (performance metrics)
   ↓
5. Returns JSON with performance data
   ↓
6. summarize_result() processes the JSON
   ↓
7. Returns image or JSON to client
```

## Key Environment Variables

```bash
# Required
ES_SERVER=https://user:pass@opensearch.host

# Optional (with defaults)
es_metadata_index=perf_scale_ci*          # Cluster metadata
es_benchmark_index=ripsaw-kube-burner-*   # Performance metrics
```

## Orion Configuration Files

Located at `/orion/examples/`:
- `small-scale-udn-l3.yaml` - Small-scale UDN L3 networking
- `med-scale-udn-l3.yaml` - Medium-scale UDN L3  
- `trt-external-payload-cluster-density.yaml` - Cluster density
- `trt-external-payload-node-density.yaml` - Node density
- `trt-external-payload-node-density-cni.yaml` - CNI node density
- `trt-external-payload-crd-scale.yaml` - CRD scale
- `metal-perfscale-cpt-virt-udn-density.yaml` - Metal virt density

Each config defines:
- Which metrics to query
- Query parameters
- Thresholds for regression detection

## How to Query Metrics via orion_mcp

### Example 1: Basic Performance Analysis

```python
from orion_mcp_client import OrionMCPClient

client = OrionMCPClient("http://localhost:3030")

# Get metrics for OCP 4.20, last 15 days
result = await client.openshift_report_on(
    versions="4.20",
    lookback="15",
    metric="podReadyLatency_P99",
    config="small-scale-udn-l3.yaml",
    options="json"
)
```

This will:
1. Query Orion with the config
2. Orion queries ES_SERVER for metrics
3. Analyze performance over 15 days
4. Detect changepoints (regressions)
5. Return JSON with full data

### Example 2: Compare Multiple Versions

```python
result = await client.openshift_report_on(
    versions="4.19,4.20,4.21",
    metric="podReadyLatency_P99",
    options="image"
)
```

Returns: Performance chart comparing all 3 versions

### Example 3: Get Available Metrics

```python
# List configs
configs = await client.get_orion_configs()

# Get metrics for a config
metrics = await client.get_orion_metrics("small-scale-udn-l3.yaml")
```

## Elasticsearch Indices Used

### Metadata Index (perf_scale_ci*)
Contains:
- uuid
- ocpVersion
- clusterName
- benchmark
- platform (AWS, GCP, etc.)
- totalNodesCount
- networkType
- jobStatus
- executionDate

### Benchmark Index (ripsaw-kube-burner-*)
Contains:
- uuid (links to metadata)
- metricName (e.g., "podReadyLatency_P99", "ovnCPU_avg")
- value (metric value)
- timestamp
- labels (node info, etc.)
- jobName

## EDivisive Algorithm

Orion uses the EDivisive changepoint detection algorithm to identify performance regressions:

1. Collects time-series metric data
2. Detects statistical changepoints (sudden shifts)
3. Flags potential regressions
4. Returns UUID of problematic runs

## Comparison: orion_mcp vs es_uuid_metrics_mcp_server

| Feature | orion_mcp | es_uuid_metrics_mcp_server |
|---------|-----------|---------------------------|
| **Purpose** | Regression analysis | Direct UUID search |
| **Complexity** | High (runs Orion CLI) | Low (direct ES queries) |
| **Performance** | Slower (full analysis) | Fast (simple queries) |
| **Data Analysis** | EDivisive regression detection | Raw data retrieval |
| **Use Case** | Detect regressions, trends | Quick UUID lookup |
| **Dependencies** | Requires Orion CLI tool | Only needs ES connection |

## When to Use Each

### Use **orion_mcp** when:
- Analyzing performance trends over time
- Detecting regressions automatically
- Comparing versions
- Generating performance charts
- Need statistical changepoint detection

### Use **es_uuid_metrics_mcp_server** when:
- Need quick UUID lookups
- Want raw metric data
- Comparing specific test runs
- Building custom analysis
- Don't need regression detection

## Testing orion_mcp

```bash
# Start orion_mcp server
cd /Users/liqcui/goproject/github.com/liqcui/orion-mcp
export ES_SERVER='https://user:pass@opensearch.host'
python3 orion_mcp.py

# Test with client
python3 -c "
import asyncio
from orion_mcp_client import OrionMCPClient

async def test():
    client = OrionMCPClient('http://localhost:3030')
    result = await client.get_release_date('4.20')
    print(result)

asyncio.run(test())
"
```

## Summary

The orion_mcp server provides **high-level performance analysis** by:
1. Running the Orion CLI tool
2. Querying OpenSearch for historical metrics
3. Detecting regressions using EDivisive
4. Generating visualizations

It's designed for **regression analysis**, not raw data queries.

For direct UUID/metrics queries, use **es_uuid_metrics_mcp_server** or **es_direct_query.py**.

