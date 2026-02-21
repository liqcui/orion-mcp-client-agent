#!/bin/bash

echo "Testing Internal Lab OpenSearch for UUIDs"
echo "=========================================="
echo ""
echo "Please set your Internal Lab OpenSearch credentials:"
echo ""
echo "export ES_SERVER=https://username:password@opensearch.example.com"
echo ""

if [ -z "$ES_SERVER" ]; then
    echo "❌ ES_SERVER not set"
    echo ""
    echo "Set it with your credentials and run this script again:"
    echo "  export ES_SERVER=https://username:password@opensearch.example.com"
    echo "  bash $0"
    exit 1
fi

echo "✅ ES_SERVER is set"
echo ""

echo "Testing UUID lookup with Internal Lab OpenSearch..."
echo ""

python3 -c "
import os
import json
from orion_mcp_client_chat import OrionCustomClient

client = OrionCustomClient(os.getenv('ES_SERVER'))

# UUIDs from Grafana
test_uuids = [
    '6ccd2597-7e9d-41b8-83d5-e2e79e51020a',
    '95eb6eff-08de-4039-a797-977ac6e0c5a3',
    '25e4439e-a477-4086-b0aa-1f3b833e52e7'
]

print('Looking up 3 UUIDs from Grafana...')
print()

results = client.get_test_runs_by_uuids(test_uuids)

if results and 'error' not in results[0]:
    print(f'✅ SUCCESS! Found {len(results)} test run(s)')
    print()
    for i, result in enumerate(results, 1):
        print(f'Test Run {i}:')
        print(f'  UUID: {result.get(\"uuid\")}')
        print(f'  Version: {result.get(\"ocpVersion\")}')
        print(f'  Benchmark: {result.get(\"benchmark\")}')
        print(f'  Timestamp: {result.get(\"timestamp\")}')
        print()

    print('Full JSON:')
    print(json.dumps(results, indent=2))
else:
    print('Still not found:')
    print(json.dumps(results[0], indent=2))
    print()
    print('Try checking:')
    print('1. Are credentials correct?')
    print('2. Is the index name correct (ospst-ripsaw-kube-burner*)?')
    print('3. Do you have access to this OpenSearch cluster?')
"

echo ""
echo "=========================================="
echo ""
echo "If successful, restart the chat server with:"
echo "  export ES_SERVER=https://username:password@opensearch.example.com"
echo "  python3 orion_mcp_client_chat.py"
