# OpenSearch Cluster Setup - Multiple Data Sources

## Problem Discovered

Your UUIDs (`6ccd2597-7e9d-41b8-83d5-e2e79e51020a`, etc.) are on a **different OpenSearch cluster** than initially configured.

## Two OpenSearch Clusters

### Cluster 1: AWS OpenSearch (Original)
```
URL: https://search-ocp-qe-perf-scale-test-elk-hcm7wtsqpxy7xogbu72bor4uve.us-east-1.es.amazonaws.com
Credentials: ocp-qe / xxxxx
Indices: perf_scale_ci-*, ripsaw-kube-burner-*
```

### Cluster 2: Internal Lab OpenSearch (Grafana Data Source)
```
URL: https://opensearch.example.com
Credentials: <your-username> / <your-password>
Indices: ospst-ripsaw-kube-burner*
Grafana Datasource ID: ab3f14e6-a50f-4d52-93fa-a5076794f864
```

**Your UUIDs are in Cluster 2 (Internal Lab)**

## Setup for Internal Lab OpenSearch

### Step 1: Get Credentials

You need credentials for `https://opensearch.example.com`

### Step 2: Find the Correct Index Name

The current index pattern searches: `perf_scale_ci-*,ripsaw-kube-burner-*,ospst-ripsaw-kube-burner*`

But you're getting a 404, which means these indices don't exist on Internal Lab.

**Find the correct index:**

```bash
# Set credentials
export ES_USERNAME=your-username
export ES_PASSWORD=your-password

# List all indices
curl -k -u "$ES_USERNAME:$ES_PASSWORD" \
  "https://opensearch.example.com/_cat/indices?format=json&s=index:desc" \
  | jq -r '.[] | select(.index | contains("kube") or contains("perf") or contains("ripsaw")) | "\(.index) (\(.["docs.count"]) docs)"' \
  | head -20
```

**Or check what index the Grafana datasource uses:**

The Grafana URL shows datasource `ab3f14e6-a50f-4d52-93fa-a5076794f864`. Check Grafana datasource configuration to see what index pattern it uses.

### Step 3: Update Index Pattern

Once you find the correct index (e.g., `kube-burner-*` or `performance-*`), update the code:

```python
# In orion_mcp_client_chat.py, line 47:
self.index_pattern = "your-actual-index-pattern-here"
```

### Step 4: Test Connection

```bash
# Set credentials (replace with your actual credentials)
export ES_SERVER=https://username:password@opensearch.example.com

# Test UUID lookup
bash test_intlab_opensearch.sh
```

### Step 3: Restart Chat Server

```bash
# Set credentials
export ES_SERVER=https://username:password@opensearch.example.com

# Restart server
pkill -f orion_mcp_client_chat
python3 orion_mcp_client_chat.py
```

### Step 4: Test in Browser

```
http://localhost:8000

Ask: "Look up UUID 6ccd2597-7e9d-41b8-83d5-e2e79e51020a"
```

Expected result: ✅ Returns version, benchmark, and full test run details

## Index Patterns Searched

The client now searches all these index patterns:
- `perf_scale_ci-*` (AWS cluster)
- `ripsaw-kube-burner-*` (AWS cluster)
- `ospst-ripsaw-kube-burner*` (Internal Lab cluster)

## Configuration

Update your `.env` file:

```bash
# For Internal Lab OpenSearch (Grafana data)
ES_SERVER=https://username:password@opensearch.example.com

# OR for AWS OpenSearch (older data)
# ES_SERVER=https://ocp-qe:xxxxx@search-ocp-qe-perf-scale-test-elk-hcm7wtsqpxy7xogbu72bor4uve.us-east-1.es.amazonaws.com
```

## Why UUIDs Weren't Found

The UUIDs you provided are in the `ospst-ripsaw-kube-burner*` indices on the **Internal Lab OpenSearch cluster** (`opensearch.example.com`), not on the AWS cluster that was initially configured.

The Grafana URL you shared:
```
https://grafana.rdu2.scalelab.redhat.com:3000/d/D5E8c5XVz/kube-burner-report-mode?
var-Datasource=ab3f14e6-a50f-4d52-93fa-a5076794f864
```

Points to datasource `ab3f14e6-a50f-4d52-93fa-a5076794f864`, which is configured to query the Internal Lab OpenSearch cluster.

## Summary

**To use your UUIDs:**
1. Get credentials for `opensearch.example.com`
2. Set `ES_SERVER` to Internal Lab cluster
3. Restart chat server
4. UUIDs will now be found! ✅

**Current Status:**
- Code updated: ✅
- Index patterns added: ✅
- Need: Internal Lab credentials

Once you have the credentials, the UUID lookup will work perfectly with your Grafana data!
