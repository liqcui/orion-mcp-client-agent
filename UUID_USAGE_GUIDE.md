# UUID Usage Guide - How to Get and Use Test Run UUIDs

## Important: Where UUIDs Come From

UUIDs must come from **actual test runs** in your OpenSearch database. You cannot use random UUIDs.

## Getting Valid UUIDs

### Method 1: From get_performance_data()

**This is the primary way to get UUIDs:**

```python
# Step 1: Get a version
versions = get_available_versions()
# Returns: ["4.22.0-0.nightly-2026-02-19-072533", ...]

# Step 2: Get performance data
data = get_performance_data("4.22.0-0.nightly-2026-02-19-072533", "cluster-density-v2")

# Step 3: Extract UUIDs from results
{
  "version": "4.22.0-0.nightly-2026-02-19-072533",
  "benchmark": "cluster-density-v2",
  "results": [
    {
      "uuid": "d2afef25-0307-4a32-ba12-428e47d7ab3a",  ← Use this UUID
      "timestamp": "2026-02-19T10:44:00Z",
      ...
    },
    {
      "uuid": "3d5fc17e-15d6-4e45-89d3-eb2096a01669",  ← Or this one
      "timestamp": "2026-02-19T09:21:32Z",
      ...
    }
  ]
}
```

### Method 2: From Previous Chat Results

If the user previously received data with UUIDs, they can reference those:

```
User: "Show me performance for version X"
LLM: [Returns data with UUIDs: abc123, def456, ghi789]

User: "Compare the first two UUIDs from that result"
LLM: [Uses abc123 and def456]
```

## Using UUIDs

### Scenario 1: User Has UUIDs from Previous Response

**User:** "Compare these UUIDs: d2afef25-0307-4a32-ba12-428e47d7ab3a, 3d5fc17e-15d6-4e45-89d3-eb2096a01669"

**LLM Should:**
1. Call `get_test_runs_by_uuid("d2afef25-0307-4a32-ba12-428e47d7ab3a,3d5fc17e-15d6-4e45-89d3-eb2096a01669")`
2. Get version and full details
3. Provide comparison

### Scenario 2: User Doesn't Know Which UUIDs to Use

**User:** "Compare the latest two test runs for cluster-density-v2"

**LLM Should:**
1. Call `get_available_versions()` → Get latest version
2. Call `get_performance_data(version, "cluster-density-v2")` → Get test runs with UUIDs
3. Take first 2 UUIDs from results
4. Optionally use `get_test_runs_by_uuid()` if more details needed
5. Provide comparison

### Scenario 3: User Provides Invalid UUIDs

**User:** "Look up UUID 25e4439e-a477-4086-b0aa-1f3b833e52e7"

**If UUID doesn't exist:**
```json
{
  "error": "No test runs found",
  "uuids_searched": ["25e4439e-a477-4086-b0aa-1f3b833e52e7"],
  "note": "UUIDs may not exist or may be older than index retention period",
  "debug_info": {
    "sample_uuids_from_database": [
      "d2afef25-0307-4a32-ba12-428e47d7ab3a",
      "3d5fc17e-15d6-4e45-89d3-eb2096a01669",
      "9c93f877-3d89-44bb-a9c9-6d117264a6f5"
    ],
    "suggestion": "Use UUIDs from get_performance_data() results"
  }
}
```

**LLM Should:**
- Inform user the UUID doesn't exist
- Show sample UUIDs from the database
- Suggest using `get_available_versions()` → `get_performance_data()` workflow

## Complete Workflow Examples

### Example 1: Discovery-Based Comparison

```
User: "Compare the latest two test runs for cluster-density-v2"

Step 1: get_available_versions()
→ ["4.22.0-0.nightly-2026-02-19-072533", "4.22.0-0.nightly-2026-02-18-151605", ...]

Step 2: get_performance_data("4.22.0-0.nightly-2026-02-19-072533", "cluster-density-v2")
→ {
    "results": [
      {"uuid": "d2afef25-...", ...},
      {"uuid": "3d5fc17e-...", ...}
    ]
  }

Step 3: Compare the 2 UUIDs directly from results
→ Analysis of d2afef25 vs 3d5fc17e
```

### Example 2: UUID-Based Lookup

```
User: "What version is UUID d2afef25-0307-4a32-ba12-428e47d7ab3a?"

Step 1: get_test_runs_by_uuid("d2afef25-0307-4a32-ba12-428e47d7ab3a")
→ {
    "uuid": "d2afef25-0307-4a32-ba12-428e47d7ab3a",
    "ocpVersion": "4.22.0-0.nightly-2026-02-19-072533",
    "benchmark": "cluster-density-v2",
    ...
  }

Step 2: Return version to user
→ "UUID d2afef25... is from version 4.22.0-0.nightly-2026-02-19-072533"
```

### Example 3: Cross-Reference from Previous Data

```
User: [Previously received data with UUIDs: abc123, def456, ghi789]
User: "Compare the first and last UUIDs"

Step 1: get_test_runs_by_uuid("abc123,ghi789")
→ Returns full details for both

Step 2: Compare
→ Analysis
```

## Testing with Real Data

```bash
# Test with real UUIDs from your database
python3 test_uuid_lookup_real.py
```

This script:
1. ✅ Gets latest version
2. ✅ Gets performance data
3. ✅ Extracts real UUIDs
4. ✅ Tests lookup with those UUIDs
5. ✅ Verifies it works

## Why Random UUIDs Don't Work

```python
# ❌ This will fail
get_test_runs_by_uuid("25e4439e-a477-4086-b0aa-1f3b833e52e7")
# Error: "No test runs found"
# Reason: This UUID doesn't exist in your database

# ✅ This works
# 1. Get real data first
data = get_performance_data("4.22.0-0.nightly-2026-02-19-072533", "cluster-density-v2")
uuid = data["results"][0]["uuid"]  # Real UUID from database

# 2. Look it up
get_test_runs_by_uuid(uuid)
# Success: Returns the test run details
```

## Summary

**Valid UUID Sources:**
1. ✅ From `get_performance_data()` results
2. ✅ From previous chat responses
3. ✅ From user's own test run records

**Invalid UUID Sources:**
1. ❌ Random/made-up UUIDs
2. ❌ UUIDs from different environments
3. ❌ UUIDs older than index retention period

**Best Practice:**
Always start with discovery (`get_available_versions` → `get_performance_data`) to get valid UUIDs, then use `get_test_runs_by_uuid` for lookups if needed.
