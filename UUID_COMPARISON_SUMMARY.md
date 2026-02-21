# UUID Metrics Comparison Summary

## Overview
This document summarizes the comparison of three UUIDs against baseline values from the reference image.

**Baseline Source:** Reference image showing "Value Y" as baseline values
**Generated:** 2026-02-21
**Total Metrics Collected:** 131 unique metric combinations

## UUIDs Compared

### UUID-1: 25e4439e-a477-4086-b0aa-1f3b833e52e7 ✅ SUCCESS
- **Cluster:** liqcui-oc4l2udn-75rxg
- **OCP Version:** 4.22.0-0.nightly-2025-12-14-165206
- **Benchmark:** udn-density-pods
- **Status:** success
- **Platform:** AWS
- **Network:** OVNKubernetes
- **Execution Date:** 2025-12-17T04:22:15Z
- **Nodes:** 30 total (24 workers: m5.xlarge)

### UUID-2: 95eb6eff-08de-4039-a797-977ac6e0c5a3
- **Cluster:** N/A (metrics only documents)
- **Benchmark:** N/A
- **Status:** N/A
- **Execution Date:** N/A

### UUID-3: 6ccd2597-7e9d-41b8-83d5-e2e79e51020a ❌ FAILURE
- **Cluster:** liqcui-ocp4l2udn-zmj76
- **OCP Version:** 4.22.0-0.nightly-2025-12-14-165206
- **Benchmark:** udn-density-pods
- **Status:** failure
- **Platform:** AWS
- **Network:** OVNKubernetes
- **Execution Date:** 2025-12-17T06:14:31Z
- **Nodes:** 30 total (24 workers: m5.xlarge)

## Baseline Metrics (From Reference Image)

The following baseline values were extracted from the reference image as "Value Y":

| Metric Name | Baseline Value (Y) |
|-------------|-------------------|
| etcdLeader | 90.16 |
| 99thEtcdDiskBackendCommitDurationSeconds | 0.016 |
| 99thEtcdDiskWalFsyncDurationSeconds | 0.003 |
| 99thEtcdRoundTripTime | 0.001 |
| avg-etcdDiskBackendCommitDurationSeconds | 0.002 |
| avg-etcdDiskWalFsyncDurationSeconds | 0.0 |
| avg-etcdRoundTripTime | 0.0 |

## Metrics Found in Database

### Matching Metrics:
- `99thEtcdDiskWalFsyncDurationSeconds` - Found in UUID-1

### Similar Metrics (different naming):
- `max-99thEtcdDiskWalFsync` - Found in UUID-1
- `max-99thEtcdDiskBackendCommit` - Found in UUID-2
- `etcdVersion` - Found in UUID-1

## Comparison Results

### UUID-1 vs Baseline
- **Metrics with baseline:** 1 matching metric found
- **99thEtcdDiskWalFsyncDurationSeconds:**
  - UUID-1 Value: 0.009828
  - Baseline (Y): 0.003
  - Difference: **+227.6%**
  - Status: **FAIL** (exceeds 20% threshold)

### UUID-3 vs Baseline
- No matching etcd metrics found in UUID-3
- UUID-3 contains different metric types (containerCPU, containerMemory, kubeletMemory, etc.)

## All Metrics Comparison

### Total Metrics: 131 unique combinations

The HTML report (`uuid_metrics_comparison.html`) contains:
- **Interactive filtering** by metric name and status
- **Color-coded status** indicators (PASS/FAIL)
- **Highlighted baseline rows** for metrics with baseline values
- **Complete metadata** for all three UUIDs
- **Sortable columns** for easy analysis

## Key Findings

1. **Limited Baseline Coverage:**
   - Only 1 out of 7 baseline metrics from the image was found in the database
   - Metric naming may differ between the reference image and actual data

2. **UUID-1 (SUCCESS) Analysis:**
   - Has 14 unique metric types
   - Includes etcd-related metrics
   - 99thEtcdDiskWalFsyncDurationSeconds shows 227% higher value than baseline

3. **UUID-3 (FAILURE) Analysis:**
   - Has 7 unique metric types
   - Focuses on container/node resources
   - No etcd metrics for baseline comparison
   - When compared against UUID-2: 9 PASS, 1 FAIL (containerMemory:dns +20.4%)

4. **Metric Distribution:**
   - UUID-1: Performance and etcd metrics
   - UUID-2: Container and worker metrics
   - UUID-3: Container and node metrics

## Files Generated

1. **uuid_metrics_comparison.html** (89 KB)
   - Interactive HTML report with filtering
   - All 131 metrics listed
   - Visual status indicators

2. **uuid_comparison_report.txt** (25 KB)
   - Text-based detailed report
   - Complete metrics table
   - Summary statistics

3. **uuid_comparison.csv** (9.9 KB)
   - CSV format for Excel/data analysis
   - All metric values and comparisons

4. **uuid_comparison.json** (52 KB)
   - JSON format for programmatic access
   - Includes metadata and summaries

## Recommendations

1. **Verify Metric Names:** The baseline metric names from the image may use different naming conventions than the actual database. Consider mapping:
   - `99thEtcdDiskWalFsyncDurationSeconds` ↔ Image baseline
   - `max-99thEtcdDiskWalFsync` ↔ Possible aggregated metric
   - `max-99thEtcdDiskBackendCommit` ↔ Backend commit metric

2. **Expand Baseline:** To get meaningful comparisons, identify which UUID or index contains the baseline metrics shown in the reference image.

3. **Focus on Common Metrics:** UUID-3 vs UUID-2 comparison shows good overlap (10 common metrics), suggesting they are from similar test phases.

## Usage

To view the HTML report:
```bash
open uuid_metrics_comparison.html
# or
firefox uuid_metrics_comparison.html
```

To filter metrics in the HTML report:
- Type in the search box to filter by metric name
- Use the dropdown to show: All / PASS only / FAIL only / With Baseline only

## Notes

- PASS criteria: Within ±20% of baseline
- FAIL criteria: Beyond ±20% of baseline
- N/A: No baseline value available for comparison
