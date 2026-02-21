# Testing Guide - Finding Correct Data in OpenSearch

This guide helps you discover what performance data exists in your OpenSearch/Elasticsearch cluster and generate working test queries.

## Quick Start

### Option 1: Bash Script (Fastest)

```bash
cd /Users/liqcui/goproject/github.com/liqcui/orion_mcp_client

# Set your OpenSearch URL
export ES_SERVER="https://your-opensearch-server:9200"

# Run the test script
./test_es_data.sh
```

### Option 2: Python Script (More Detailed)

```bash
cd /Users/liqcui/goproject/github.com/liqcui/orion_mcp_client
source venv/bin/activate

# Set your OpenSearch URL
export ES_SERVER="https://your-opensearch-server:9200"

# Run the Python test script
python3 test_orion_data.py
```

## What These Scripts Do

### 10 Automated Tests

Both scripts run comprehensive tests to discover your data:

1. **✓ Cluster Health** - Verify OpenSearch is accessible and healthy
2. **✓ List Indices** - Find performance data indices (`perf_scale_ci-*`)
3. **✓ Find Versions** - Discover available OpenShift versions (4.18, 4.20, etc.)
4. **✓ Find Configurations** - List test configurations (cluster-density-v2, etc.)
5. **✓ Sample Document** - Show actual document structure
6. **✓ Recent Data** - Count documents in last 7 days
7. **✓ Version Query** - Test querying specific version
8. **✓ Field Mappings** - Analyze available fields
9. **✓ Sample Queries** - Generate working test queries
10. **✓ Recommendations** - Provide next steps

### Example Output

```
╔════════════════════════════════════════════════════════════╗
║   OpenSearch Data Discovery for Orion MCP                 ║
╚════════════════════════════════════════════════════════════╝

[Test 1] Checking cluster health...
  ✓ Cluster is green

[Test 2] Listing performance indices...
INDEX                                    DOCS.COUNT STORE.SIZE
perf_scale_ci-000051                           217      1.3mb
perf_scale_ci-000050                          1540      3.7mb
perf_scale_ci-000049                          2312     11.2mb

[Test 3] Finding available OpenShift versions...
Found versions:
  4.20 (1234 documents)
  4.18 (987 documents)
  4.21 (456 documents)

[Test 4] Finding available configurations...
Found configurations (field: benchmark.keyword):
  cluster-density-v2 (2345 documents)
  node-density-heavy (1234 documents)
  metal-perfscale-cpt-virt-udn-density (567 documents)

[Test 5] Sample document structure:
{
  "version": "4.20",
  "benchmark": "cluster-density-v2",
  "uuid": "abc123...",
  "timestamp": "2026-02-15T10:00:00Z"
}

...

[Test 10] Summary & Recommendations
═══════════════════════════════════════════════════════
✓ Data is available in OpenSearch

Recommended Test Queries:

1. Via API:
curl -X POST http://localhost:8082/api/tools/openshift_report_on \
  -H "Content-Type: application/json" \
  -d '{
    "versions": "4.20",
    "lookback": "30",
    "config": "cluster-density-v2"
  }'

2. Via Chat UI:
"Show me performance data for OpenShift version 4.20
using the cluster-density-v2 configuration from the last 30 days."
```

## Common Issues & Solutions

### Issue 1: "No versions found"

**Cause:** Field name might be different than `version.keyword`

**Solution:** Check Test 5 output for actual field names. Common alternatives:
- `ocpVersion.keyword`
- `ocp_version.keyword`
- `cluster_version.keyword`

**Fix:** Update Orion MCP server configuration to use correct field name.

### Issue 2: "No configurations found"

**Cause:** Field name might be different than `benchmark.keyword`

**Solution:** Scripts test multiple field names:
- `benchmark.keyword`
- `config.keyword`
- `workload.keyword`
- `scenario.keyword`

Check Test 4 output to see which field works.

### Issue 3: "No documents in last 30 days"

**Cause:** Data might be older or not being indexed

**Solutions:**
1. Increase lookback window in test queries
2. Check if new test runs are being indexed
3. Verify data pipeline is running

### Issue 4: "Connection refused"

**Cause:** Wrong ES_SERVER URL or authentication required

**Solutions:**
```bash
# Test connection manually
curl -k $ES_SERVER/_cluster/health

# If authentication required, add credentials
export ES_USER="username"
export ES_PASSWORD="password"

# Modify script to use auth:
curl -k -u "$ES_USER:$ES_PASSWORD" $ES_SERVER/_cluster/health
```

## Interpreting Results

### ✅ Success Indicators

```
✓ Cluster is green/yellow
✓ Indices found: perf_scale_ci-*
✓ Versions available: 3+
✓ Configurations available: 5+
✓ Recent documents: 100+
```

**Action:** Use the generated sample queries in your MCP client!

### ⚠️ Warning Indicators

```
⚠ No versions found in version.keyword field
⚠ No configurations found in standard fields
⚠ Limited data (< 100 documents)
```

**Action:** Check Test 5 output for actual field names and update Orion config.

### ❌ Error Indicators

```
✗ Cluster is red
✗ No indices found
✗ No documents in last 30 days
✗ Connection refused
```

**Action:** Fix OpenSearch connectivity or data pipeline issues.

## Using the Results

### 1. Enable Automatic Field Mapping

Add ES_SERVER to your .env file:

```bash
cd /Users/liqcui/goproject/github.com/liqcui/orion_mcp_client
echo 'ES_SERVER=https://your-opensearch:9200' >> .env
```

### 2. Start Chat Client

```bash
python3 orion_mcp_client_chat.py
```

The custom tools with field mapping are now automatically available.

### 3. Use in Chat UI

Open http://localhost:8082/ui and try:

```
"What versions are available?"
```

Then use the exact version from the response:

```
"Show me performance data for version 4.22.0-0.nightly-2026-02-08-124411
using the cluster-density-v2 configuration from the last 30 days."
```

### 4. Compare Multiple Versions

```
"Compare the performance of the latest two available versions
for the cluster-density-v2 configuration."
```

## Advanced Usage

### Custom Index Pattern

```bash
# Test different index pattern
export INDICES_PATTERN="your-custom-index-*"
./test_es_data.sh
```

### Specific Time Range

Edit the scripts to change the time range:

```bash
# In test_es_data.sh, line ~95
"range": {"timestamp": {"gte": "now-90d"}}  # Change from 7d to 90d
```

### Debug Mode

```bash
# Enable verbose output
set -x  # In bash script
./test_es_data.sh
```

## Automatic Field Mapping

The chat client now handles field mapping automatically:

### How It Works

1. **Set ES_SERVER** in your `.env` file
2. **Start chat client** - custom tools are automatically added
3. **Query via chat** - LLM uses correct field names automatically

No manual configuration or server changes needed!

See [QUICK_SETUP.md](QUICK_SETUP.md:1) for details.

## Troubleshooting Checklist

- [ ] ES_SERVER environment variable is set correctly
- [ ] OpenSearch is accessible (cluster health = green/yellow)
- [ ] Indices exist and contain data (perf_scale_ci-*)
- [ ] Versions are available in version.keyword field
- [ ] Configurations are available in benchmark.keyword field
- [ ] Documents exist in the specified time range
- [ ] MCP server is running and using same ES_SERVER
- [ ] MCP client can connect to MCP server
- [ ] Field names match between scripts and Orion config

## Getting Help

If tests fail or data isn't found:

1. **Check script output** - Look for specific error messages
2. **Run Test 5** - See actual document structure
3. **Verify ES_SERVER** - Confirm correct OpenSearch URL
4. **Check indices** - Ensure data is being indexed
5. **Review Orion logs** - Check for configuration errors

## Summary

These test scripts help you:
- ✅ Discover what data exists in OpenSearch
- ✅ Identify correct field names and values
- ✅ Generate working test queries
- ✅ Verify MCP client connectivity
- ✅ Troubleshoot configuration issues

Run them anytime you need to debug data availability or configuration problems!

---

**Happy Testing! 🚀**
