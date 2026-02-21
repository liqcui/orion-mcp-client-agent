#!/usr/bin/env python3
"""
Find which index contains the UUIDs
"""
import os
import requests
import json
from requests.auth import HTTPBasicAuth

ES_SERVER = os.getenv('ES_SERVER')
if not ES_SERVER:
    print("❌ ES_SERVER not set")
    exit(1)

# Parse credentials
import re
match = re.search(r'https?://([^:]+):([^@]+)@(.+)', ES_SERVER)
if not match:
    print("❌ Could not parse ES_SERVER")
    exit(1)

username = match.group(1)
password = match.group(2)
host = match.group(3)
base_url = f"https://{host}"

auth = HTTPBasicAuth(username, password)

print("🔍 Searching for UUIDs in OpenSearch...")
print()

test_uuids = [
    "6ccd2597-7e9d-41b8-83d5-e2e79e51020a",
    "95eb6eff-08de-4039-a797-977ac6e0c5a3",
    "25e4439e-a477-4086-b0aa-1f3b833e52e7"
]

# Try different index patterns
index_patterns = [
    "perf_scale_ci-*",
    "ripsaw-kube-burner-*",
    "kube-burner-*",
    "*"  # All indices (last resort)
]

for index_pattern in index_patterns:
    print(f"Trying index pattern: {index_pattern}")

    for uuid in test_uuids:
        query = {
            "size": 1,
            "query": {
                "bool": {
                    "should": [
                        {"term": {"uuid.keyword": uuid}},
                        {"term": {"uuid": uuid}}
                    ],
                    "minimum_should_match": 1
                }
            },
            "_source": ["uuid", "ocpVersion", "benchmark", "timestamp", "metricName", "jobConfig"]
        }

        try:
            response = requests.post(
                f"{base_url}/{index_pattern}/_search",
                json=query,
                auth=auth,
                headers={"Content-Type": "application/json"},
                timeout=10
            )

            if response.status_code == 200:
                result = response.json()
                hits = result.get("hits", {}).get("hits", [])

                if hits:
                    hit = hits[0]
                    index_name = hit["_index"]
                    source = hit["_source"]

                    print(f"  ✅ Found UUID {uuid[:8]}... in index: {index_name}")
                    print(f"     ocpVersion: {source.get('ocpVersion', 'N/A')}")
                    print(f"     benchmark: {source.get('benchmark', 'N/A')}")
                    print(f"     metricName: {source.get('metricName', 'N/A')}")
                    print(f"     jobConfig: {source.get('jobConfig', {}).get('name', 'N/A')}")
                    print(f"     timestamp: {source.get('timestamp', 'N/A')}")
                    print()

                    # Found it, no need to try other patterns
                    break
        except Exception as e:
            print(f"  ❌ Error querying {index_pattern}: {e}")

    print()

# Also list all indices
print("📋 Listing all indices...")
try:
    response = requests.get(
        f"{base_url}/_cat/indices?format=json&s=index:desc",
        auth=auth,
        timeout=10
    )

    if response.status_code == 200:
        indices = response.json()

        # Filter for potentially relevant indices
        relevant = [idx for idx in indices if any(keyword in idx['index'] for keyword in
                   ['kube-burner', 'perf', 'ripsaw', 'benchmark', 'udn'])]

        print(f"Found {len(relevant)} potentially relevant indices:")
        for idx in relevant[:20]:  # Show first 20
            print(f"  - {idx['index']} ({idx['docs.count']} docs)")
    else:
        print(f"❌ Failed to list indices: {response.status_code}")
except Exception as e:
    print(f"❌ Error listing indices: {e}")
