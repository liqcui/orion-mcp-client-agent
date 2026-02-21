#!/usr/bin/env python3
"""
Test UUID lookup with REAL UUIDs from the database
"""
import os
import json
from orion_mcp_client_chat import OrionCustomClient

# Load ES_SERVER from environment
ES_SERVER = os.getenv('ES_SERVER')

if not ES_SERVER:
    print("❌ ES_SERVER not set in environment")
    exit(1)

print("✅ ES_SERVER loaded")
print()

# Create custom client
client = OrionCustomClient(ES_SERVER)

print("Step 1: Get available versions")
versions = client.get_versions_with_data(lookback_days=30)
if not versions:
    print("❌ No versions found")
    exit(1)

latest_version = versions[0]
print(f"✅ Latest version: {latest_version}")
print()

print("Step 2: Get available benchmarks")
benchmarks = client.get_configurations_with_data(lookback_days=30)
if not benchmarks:
    print("❌ No benchmarks found")
    exit(1)

# Use cluster-density-v2 if available, otherwise first benchmark
benchmark = "cluster-density-v2" if "cluster-density-v2" in benchmarks else benchmarks[0]
print(f"✅ Using benchmark: {benchmark}")
print()

print(f"Step 3: Get performance data for {latest_version} + {benchmark}")
perf_data = client.get_performance_data(latest_version, benchmark, lookback_days=30)

if "error" in perf_data:
    print(f"❌ Error: {perf_data['error']}")
    exit(1)

results = perf_data.get("results", [])
if not results:
    print("❌ No results found")
    exit(1)

print(f"✅ Found {len(results)} test runs")
print()

# Get first 3 UUIDs
test_uuids = [r["uuid"] for r in results[:3]]
print(f"Step 4: Test UUID lookup with {len(test_uuids)} REAL UUIDs:")
for uuid in test_uuids:
    print(f"  - {uuid}")
print()

# Test the UUID lookup
print("Step 5: Calling get_test_runs_by_uuids()...")
lookup_results = client.get_test_runs_by_uuids(test_uuids)

if not lookup_results:
    print("❌ No results returned")
    exit(1)

if "error" in lookup_results[0]:
    print("❌ Error:", json.dumps(lookup_results[0], indent=2))
    exit(1)

print(f"✅ SUCCESS! Found {len(lookup_results)} test run(s)")
print()

# Display results
for i, result in enumerate(lookup_results, 1):
    print(f"Test Run {i}:")
    print(f"  UUID: {result.get('uuid')}")
    print(f"  Version: {result.get('ocpVersion')}")
    print(f"  Benchmark: {result.get('benchmark')}")
    print(f"  Timestamp: {result.get('timestamp')}")
    print(f"  Status: {result.get('jobStatus')}")
    print(f"  Cluster: {result.get('clusterType')}")
    print()

print("=" * 60)
print("✅ UUID Lookup Feature Working!")
print("=" * 60)
print()
print("Now you can use UUIDs from get_performance_data() results")
print("and look them up later with get_test_runs_by_uuid()!")
print()
print("Full JSON:")
print(json.dumps(lookup_results, indent=2))
