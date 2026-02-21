# 404 Error Troubleshooting - Index Not Found

## Problem

**Error:** `ES query failed: 404`

**Meaning:** The index pattern we're searching doesn't exist on the OpenSearch cluster.

**Current index pattern:**
```
perf_scale_ci-*,ripsaw-kube-burner-*,ospst-ripsaw-kube-burner*
```

This pattern works on AWS OpenSearch but **not** on Internal Lab OpenSearch.

## Solution

### Step 1: Find the Correct Index

Run the helper script:

```bash
# Set ES_SERVER with credentials
export ES_SERVER=https://username:password@opensearch.example.com

# Run the script
bash find_correct_index.sh
```

This will list all indices on the cluster and show you which ones might contain your data.

### Step 2: Verify UUID Exists in Index

Once you identify a candidate index, verify it contains your UUID:

```bash
# Replace INDEX_NAME with the actual index name
curl -k -u "username:password" \
  "https://opensearch.example.com/INDEX_NAME/_search" \
  -H "Content-Type: application/json" \
  -d '{"query":{"term":{"uuid":"6ccd2597-7e9d-41b8-83d5-e2e79e51020a"}},"size":1}'
```

If you get results, you found the correct index!

### Step 3: Update the Code

Edit `orion_mcp_client_chat.py` at line 47:

```python
# Before
self.index_pattern = "perf_scale_ci-*,ripsaw-kube-burner-*,ospst-ripsaw-kube-burner*"

# After (use the index you found)
self.index_pattern = "your-actual-index-pattern"
```

Examples:
- `kube-burner-*`
- `performance-scale-*`
- `ocp-perf-*`
- Or specific index: `kube-burner-2026-02`

### Step 4: Restart and Test

```bash
pkill -f orion_mcp_client_chat
python3 orion_mcp_client_chat.py
```

Then test:
```
"Look up UUID 6ccd2597-7e9d-41b8-83d5-e2e79e51020a"
```

## Alternative: Check Grafana Configuration

The Grafana URL shows datasource `ab3f14e6-a50f-4d52-93fa-a5076794f864`.

You can find the index pattern Grafana uses by:

1. Log into Grafana: `https://grafana.rdu2.scalelab.redhat.com:3000`
2. Go to Configuration → Data Sources
3. Find datasource `ab3f14e6-a50f-4d52-93fa-a5076794f864`
4. Check the "Index name" or "Index pattern" field
5. Use that exact pattern in the code

## Common Index Patterns

Different OpenSearch clusters use different naming:

| Cluster | Index Pattern |
|---------|---------------|
| AWS OpenSearch | `perf_scale_ci-*,ripsaw-kube-burner-*` |
| Internal Lab (?) | Unknown - needs investigation |
| Upstream | `upstream-ovnk-kube-burner` |

## Why This Happens

Different teams/environments use different index naming conventions:
- Some use time-based indices: `kube-burner-2026-02-*`
- Some use aliases: `performance-data`
- Some use prefixes: `ospst-*`, `ocp-perf-*`

The only way to know is to check what exists on the specific cluster.

---

**Next Step:** Run `find_correct_index.sh` to discover the actual index pattern.
