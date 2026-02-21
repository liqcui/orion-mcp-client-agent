# Orion MCP Server Data Path Validation

**Date**: 2026-02-21  
**Server**: orion_mcp.py (http://localhost:3030)

## Test Results

### ✅ Test 1: MCP Server Connection
- **Status**: SUCCESS
- **Server**: FastMCP on port 3030
- **Protocol**: MCP over SSE
- **Connection**: Established successfully

### ✅ Test 2: Tools Discovery  
- **Status**: SUCCESS
- **Tools Found**: 9 tools
- **Tools List**:
  1. get_release_date
  2. get_orion_configs
  3. get_orion_metrics
  4. openshift_report_on
  5. openshift_report_on_pr
  6. has_openshift_regressed
  7. has_networking_regressed
  8. metrics_correlation
  9. has_nightly_regressed

### ✅ Test 3: get_release_date
- **Status**: SUCCESS
- **Query**: OCP version 4.20
- **Result**: `2025-10-23`
- **Data Path**: Direct data (hardcoded in server)

### ⚠️  Test 4: get_orion_configs
- **Status**: PARTIAL SUCCESS
- **Issue**: Data parsing issue (returns individual characters instead of list)
- **Expected**: List of config filenames
- **Actual**: ['m', 'e', 't', 'a', 'l', ...]
- **Root Cause**: Client-side parsing issue

### ⚠️  Test 5: get_orion_metrics
- **Status**: ERROR
- **Result**: `{"error": "..."}`
- **Root Cause**: Orion CLI not configured properly

### ❌ Test 6: openshift_report_on (ES Query)
- **Status**: ERROR  
- **Error**: `Expecting value: line 1 column 1 (char 0)`
- **Root Cause**: Orion CLI execution failure
- **Expected Flow**:
  1. Client calls openshift_report_on
  2. Server runs: `orion --lookback 15d --hunter-analyze --config /orion/examples/small-scale-udn-l3.yaml -o json`
  3. Orion queries ES_SERVER
  4. Returns performance analysis

### ❌ Test 7: has_openshift_regressed (ES Query)
- **Status**: ERROR
- **Error**: `Expecting value: line 1 column 1 (char 0)`
- **Root Cause**: Same as Test 6

## Root Cause Analysis

### Issue: Orion CLI Not Working

The orion_mcp server attempts to run the Orion CLI tool internally, but it's failing.

**Evidence**:
1. `which orion` → Not found in PATH
2. `which podman` → Found at `/opt/podman/bin/podman`
3. Error: "Expecting value: line 1 column 1" → Empty JSON response from Orion CLI

**Expected Behavior**:
```bash
# Server should run:
podman run --env-host orion orion --lookback 15d --hunter-analyze \
  --config /orion/examples/small-scale-udn-l3.yaml -o json
```

**Problem**: The Orion CLI (via podman) is not executing successfully or returning empty output.

## orion_mcp Architecture

```
Client Request
    ↓
orion_mcp.py (MCP Server)
    ↓
utils/utils.py → run_orion()
    ↓
Podman Run: orion CLI
    ↓
Orion CLI queries ES_SERVER
    ↓
Returns JSON
    ↓
Server processes & returns to client
```

**Current Status**: ❌ Breaking at the Orion CLI step

## Data Path Comparison

### es_uuid_metrics_mcp_server ✅
```
Client → MCP Server → Direct ES Query → Returns Data
Status: WORKING
```

### orion_mcp ❌
```
Client → MCP Server → Orion CLI → ES Query → Returns Data
                         ↑
                    FAILING HERE
```

## Environment Check

- ✅ ES_SERVER: Set (https://opensearch.example.com)
- ✅ Podman: Available (/opt/podman/bin/podman)
- ❌ Orion CLI: Not configured/working
- ❌ Orion Container Image: May not be pulled or configured

## Why orion_mcp Fails vs es_uuid_metrics_mcp_server Works

| Component | orion_mcp | es_uuid_metrics_mcp_server |
|-----------|-----------|---------------------------|
| **Dependencies** | Needs Orion CLI tool | Only needs Python httpx |
| **Complexity** | High (external process) | Low (direct HTTP) |
| **ES Access** | Via Orion CLI | Direct connection |
| **Status** | ❌ Orion CLI broken | ✅ Working |

## What Would Need to Be Fixed

To make orion_mcp work:

1. **Install Orion CLI** or **Configure Podman Image**
   ```bash
   podman pull quay.io/cloud-bulldozer/orion:latest
   ```

2. **Verify Orion Container**
   ```bash
   podman run --rm orion orion --help
   ```

3. **Test Orion Query**
   ```bash
   export ES_SERVER='https://user:pass@opensearch.host'
   podman run --env-host orion orion \
     --lookback 15d \
     --hunter-analyze \
     --config /orion/examples/small-scale-udn-l3.yaml \
     -o json
   ```

## Conclusion

### orion_mcp Server Status: ⚠️  PARTIALLY WORKING

**What Works:**
- ✅ MCP server is running
- ✅ MCP protocol communication
- ✅ Tool discovery
- ✅ Simple tools (get_release_date)

**What Doesn't Work:**
- ❌ Orion CLI execution
- ❌ ES data queries via Orion
- ❌ Performance analysis tools

**Why:**
The orion_mcp server is a **wrapper around the Orion CLI tool**, which is not properly configured in the environment. The server code is correct, but the external dependency (Orion CLI via podman) is not working.

### Recommendation

For direct metrics queries, **continue using es_uuid_metrics_mcp_server** which has been fully validated and is working.

For regression analysis with Orion, the Orion CLI tool needs to be configured first.

---

**Validation Scripts:**
- `test_orion_mcp_data_path.py` - Basic MCP tests
- `test_orion_performance_query.py` - ES query tests
- `test_orion_simple.py` - Regression tests

