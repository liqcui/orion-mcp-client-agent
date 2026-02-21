# Tool Priority Guide - Custom vs MCP Tools

## Overview

The chat client has **two types of tools**:

1. **Custom Tools** (Direct OpenSearch) - Always work, always prioritized
2. **MCP Server Tools** (Via Orion MCP) - May fail if server has issues

---

## Tool Priority

### 🥇 PRIMARY TOOLS (Always Use First)

These query OpenSearch **directly** and **always work**:

| Tool | Purpose | When to Use |
|------|---------|-------------|
| `get_available_versions()` | List versions | **FIRST** - Before any query |
| `get_available_benchmarks()` | List benchmarks | **SECOND** - To see configs |
| `get_performance_data()` | Get data | **THIRD** - For actual data |

**Key Benefits:**
- ✅ Query OpenSearch directly
- ✅ Correct field mapping (ocpVersion, benchmark)
- ✅ Work even if MCP server is down
- ✅ Always return data if it exists

---

### 🥈 SECONDARY TOOLS (Use If Needed)

These go through the MCP server and may fail:

- `get_orion_configs()` - List Orion YAML configs
- `get_orion_metrics()` - Get metrics from YAML
- `openshift_report_on()` - Generate reports
- `has_openshift_regressed()` - Regression detection
- etc.

**Limitations:**
- ⚠️ May fail if MCP server has issues
- ⚠️ May have field mapping issues
- ⚠️ May return "Expecting value: line 1 column 1 (char 0)" errors
- ⚠️ Depend on Orion library configuration

---

## Required Workflow

### For ANY Performance Query

```
1. get_available_versions()
   ↓
2. get_available_benchmarks()
   ↓
3. get_performance_data(version, benchmark)
   ↓
4. (Optional) Use other tools for analysis
```

**Never skip steps 1-2!**

---

## Example: User Asks About Performance

### ❌ WRONG Approach

```
User: "Show me performance for OpenShift 4.22"

Bad LLM Response:
1. Calls openshift_report_on(versions="4.22")
2. Gets error: "No data found"
3. Tells user no data exists
```

**Problem:** Skipped discovery, used wrong version format, used secondary tool first

---

### ✅ CORRECT Approach

```
User: "Show me performance for OpenShift 4.22"

Good LLM Response:
1. Calls get_available_versions(30)
   → Returns: ["4.22.0-0.nightly-2026-02-08-124411", "4.22.0-0.nightly-2026-02-05-092314", ...]

2. Calls get_available_benchmarks(30)
   → Returns: ["cluster-density-v2", "workers-scale", "node-density-heavy", ...]

3. Picks latest 4.22 version: "4.22.0-0.nightly-2026-02-08-124411"

4. Calls get_performance_data("4.22.0-0.nightly-2026-02-08-124411", "cluster-density-v2", 30)
   → Returns: Full performance data with 10+ test runs

5. Analyzes and presents results to user
```

**Why This Works:**
- ✅ Discovers actual versions first
- ✅ Uses exact version string
- ✅ Uses primary tools that always work
- ✅ Gets real data

---

## Error Recovery

### When MCP Tools Fail

```
Scenario: User asks for metrics from "small-scale-udn-l3.yaml"

Step 1: Try get_orion_metrics("small-scale-udn-l3.yaml")
Result: Error - "Expecting value: line 1 column 1 (char 0)"

Step 2: Fall back to custom tools
- Call get_available_versions()
- Call get_available_benchmarks()
- Use get_performance_data() instead

Step 3: Explain to user:
"The Orion configuration file 'small-scale-udn-l3.yaml' is not available.
However, I found these available benchmarks: cluster-density-v2, workers-scale...
Would you like me to query one of these instead?"
```

---

## System Prompt Instructions

The LLM receives these instructions:

```
**CRITICAL - ALWAYS USE CUSTOM TOOLS FIRST:**
1. **ALWAYS use custom tools FIRST**
2. These custom tools query OpenSearch directly
3. Only use other MCP tools if custom tools don't have the data
4. If other tools fail, fall back to custom tools

**Required Workflow:**
1. FIRST: Call get_available_versions()
2. SECOND: Call get_available_benchmarks()
3. THIRD: Use EXACT strings with get_performance_data()
4. NEVER guess version strings - always discover first
```

---

## Tool Descriptions

### get_available_versions()

```
[PRIMARY TOOL - USE THIS FIRST]
Get list of available OpenShift versions from performance data.
This tool queries OpenSearch DIRECTLY with correct field mapping.
ALWAYS call this BEFORE querying specific performance data.
This tool ALWAYS works even if other MCP tools fail.
```

### get_available_benchmarks()

```
[PRIMARY TOOL - USE THIS FIRST]
Get list of available benchmark/configuration names.
This tool queries OpenSearch DIRECTLY with correct field mapping.
ALWAYS call this to discover what benchmarks are available.
This tool ALWAYS works even if other MCP tools fail.
```

### get_performance_data()

```
[PRIMARY TOOL - USE THIS FOR DATA]
Get detailed performance data for specific version and benchmark.
This tool queries OpenSearch DIRECTLY with correct field mapping.
REQUIRED: Call get_available_versions() and get_available_benchmarks() FIRST.
This tool ALWAYS works even if other MCP tools fail.
```

---

## Common Mistakes

### ❌ Mistake 1: Skipping Discovery

```python
# Wrong
get_performance_data("4.22", "some-benchmark")

# Right
versions = get_available_versions()
version = versions[0]  # Use exact string
get_performance_data(version, "cluster-density-v2")
```

### ❌ Mistake 2: Using Short Version Strings

```python
# Wrong
get_performance_data("4.22", "cluster-density-v2")

# Right
get_performance_data("4.22.0-0.nightly-2026-02-08-124411", "cluster-density-v2")
```

### ❌ Mistake 3: Guessing Benchmark Names

```python
# Wrong
get_performance_data(version, "cluster-density")  # Guessed name

# Right
benchmarks = get_available_benchmarks()
get_performance_data(version, benchmarks[0])  # Use exact name
```

### ❌ Mistake 4: Using MCP Tools First

```python
# Wrong - MCP tool first
openshift_report_on(versions="4.22")  # May fail

# Right - Custom tool first
versions = get_available_versions()
get_performance_data(versions[0], benchmark)  # Always works
```

---

## Benefits of Tool Priority

### Reliability
- ✅ Custom tools always work (direct OpenSearch)
- ✅ No dependency on MCP server status
- ✅ Correct field mapping guaranteed

### User Experience
- ✅ Faster responses (fewer failed attempts)
- ✅ Accurate data (exact version strings)
- ✅ Better error messages (know what's available)

### Debugging
- ✅ Always know what data exists
- ✅ Clear error messages when data missing
- ✅ Easy to troubleshoot issues

---

## Testing

### Test Custom Tools Priority

```
User: "What versions are available?"

Expected:
1. Calls get_available_versions()
2. Returns list of versions
3. No MCP server tools used
```

### Test Error Recovery

```
User: "Show metrics from small-scale-udn-l3.yaml"

Expected:
1. Tries get_orion_metrics() - fails
2. Falls back to get_available_benchmarks()
3. Shows user what's actually available
4. Suggests alternatives
```

---

## Summary

**Rule #1:** Always use custom tools first
**Rule #2:** Always discover before querying
**Rule #3:** Always use exact strings
**Rule #4:** Fall back to custom tools if MCP fails

Following these rules ensures:
- ✅ Queries always work
- ✅ Data is always found (if it exists)
- ✅ Users get accurate responses
- ✅ No misleading "no data" errors

---

**Remember:** Custom tools are your **primary data source**. MCP tools are **secondary/optional**.
