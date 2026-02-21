#!/usr/bin/env python3
"""
Test script for UUID lookup feature
"""
import os
import json
from orion_mcp_client_chat import OrionCustomClient

# Load ES_SERVER from environment
ES_SERVER = os.getenv('ES_SERVER')

if not ES_SERVER:
    print("❌ ES_SERVER not set in environment")
    print("Please set: export ES_SERVER='https://user:pass@your-server:9200'")
    exit(1)

print("✅ ES_SERVER loaded (credentials masked)")
print()

# Create custom client
client = OrionCustomClient(ES_SERVER)

# Test UUIDs from the user's example
test_uuids = [
    "25e4439e-a477-4086-b0aa-1f3b833e52e7",
    "95eb6eff-08de-4039-a797-977ac6e0c5a3",
    "6ccd2597-7e9d-41b8-83d5-e2e79e51020a"
]

print(f"🔍 Looking up {len(test_uuids)} UUIDs...")
print()

# Test the new method
results = client.get_test_runs_by_uuids(test_uuids)

if not results:
    print("❌ No results returned")
elif "error" in results[0]:
    print("❌ Error:", results[0]["error"])
    print()
    print("Note:", results[0].get("note", ""))
    print("UUIDs searched:", results[0].get("uuids_searched", []))
else:
    print(f"✅ Found {len(results)} test run(s)")
    print()

    # Group by version
    version_groups = {}
    for result in results:
        version = result.get("ocpVersion", "unknown")
        if version not in version_groups:
            version_groups[version] = []
        version_groups[version].append(result)

    # Display results
    for version, runs in version_groups.items():
        print(f"📦 Version: {version}")
        print(f"   Benchmark: {runs[0].get('benchmark', 'unknown')}")
        print(f"   Test runs: {len(runs)}")
        print()

        for run in runs:
            print(f"   UUID: {run.get('uuid')}")
            print(f"   Timestamp: {run.get('timestamp')}")
            print(f"   Status: {run.get('jobStatus')}")
            print(f"   Cluster: {run.get('clusterType')}")
            print(f"   Network: {run.get('networkType')}")
            print()

    print("📄 Full JSON:")
    print(json.dumps(results, indent=2))

print()
print("✅ Test complete!")
print()
print("Now the LLM can:")
print("1. Accept UUIDs from user")
print("2. Call get_test_runs_by_uuid('uuid1,uuid2,uuid3')")
print("3. Get version, benchmark, and all metadata")
print("4. Use that data for comparison/analysis")
