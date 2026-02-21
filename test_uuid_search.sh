#!/bin/bash

echo "Testing UUID Lookup with REAL UUIDs from your database"
echo "=========================================================="
echo ""
echo "Your database contains these sample UUIDs:"
echo "  - 55b22918-7ac6-4533-b236-43d86e1ccfa8"
echo "  - 6abc212e-9e3e-48d8-a094-1bf99bb53300"
echo "  - fb5fceff-d5c2-4772-bce9-4c43b68eac16"
echo ""
echo "Testing with first UUID..."
echo ""

python3 -c "
import os
import json
from orion_mcp_client_chat import OrionCustomClient

ES_SERVER = os.getenv('ES_SERVER')
client = OrionCustomClient(ES_SERVER)

# Use a real UUID from your database
test_uuid = '55b22918-7ac6-4533-b236-43d86e1ccfa8'

print(f'Looking up UUID: {test_uuid}')
print()

results = client.get_test_runs_by_uuids([test_uuid])

if results and 'error' not in results[0]:
    print('✅ SUCCESS! Found test run:')
    print()
    result = results[0]
    print(f\"  UUID: {result.get('uuid')}\")
    print(f\"  Version: {result.get('ocpVersion')}\")
    print(f\"  Benchmark: {result.get('benchmark')}\")
    print(f\"  Timestamp: {result.get('timestamp')}\")
    print(f\"  Status: {result.get('jobStatus')}\")
    print(f\"  Cluster: {result.get('clusterType')}\")
    print(f\"  Network: {result.get('networkType')}\")
    print()
    print('Full JSON:')
    print(json.dumps(result, indent=2))
else:
    print('❌ Error:', json.dumps(results[0], indent=2))
"

echo ""
echo "=========================================================="
echo "Now try this in the browser:"
echo ""
echo "http://localhost:8000"
echo ""
echo "Ask: 'Look up UUID 55b22918-7ac6-4533-b236-43d86e1ccfa8'"
echo ""
