#!/bin/bash

echo "Finding Correct OpenSearch Index"
echo "=================================="
echo ""

# Check if ES_SERVER is set
if [ -z "$ES_SERVER" ]; then
    echo "❌ ES_SERVER not set"
    echo ""
    echo "Please set it:"
    echo "  export ES_SERVER=https://username:password@opensearch.example.com"
    echo ""
    exit 1
fi

# Parse credentials and host from ES_SERVER
if [[ $ES_SERVER =~ https://([^:]+):([^@]+)@(.+) ]]; then
    USERNAME="${BASH_REMATCH[1]}"
    PASSWORD="${BASH_REMATCH[2]}"
    HOST="${BASH_REMATCH[3]}"
else
    echo "❌ Could not parse ES_SERVER"
    echo "Expected format: https://username:password@host"
    exit 1
fi

echo "✅ Credentials parsed"
echo "   Host: $HOST"
echo "   Username: $USERNAME"
echo ""

echo "Fetching indices from OpenSearch..."
echo ""

# Get all indices
RESPONSE=$(curl -s -k -u "$USERNAME:$PASSWORD" \
  "https://$HOST/_cat/indices?format=json&s=index:desc")

if [ $? -ne 0 ]; then
    echo "❌ Failed to connect to OpenSearch"
    exit 1
fi

# Check if response is empty or not JSON
if [ -z "$RESPONSE" ]; then
    echo "❌ Empty response from OpenSearch"
    echo ""
    echo "Trying without SSL verification..."
    RESPONSE=$(curl -s -k -u "$USERNAME:$PASSWORD" \
      "https://$HOST/_cat/indices?format=json" 2>&1)
    echo "Response: $RESPONSE"
    exit 1
fi

# Show first 200 chars of response for debugging
echo "Response preview: ${RESPONSE:0:200}"
echo ""

# Filter for relevant indices
echo "$RESPONSE" | python3 -c "
import json
import sys

try:
    indices = json.load(sys.stdin)

    # Filter for kube-burner, perf, ripsaw, benchmark related
    keywords = ['kube', 'perf', 'ripsaw', 'benchmark', 'udn', 'ospst', 'scale']

    relevant = [idx for idx in indices
                if any(kw in idx['index'].lower() for kw in keywords)]

    if not relevant:
        print('❌ No relevant indices found')
        print('')
        print('Try listing ALL indices:')
        print('  curl -k -u USERNAME:PASSWORD https://$HOST/_cat/indices?format=json')
        sys.exit(1)

    print(f'Found {len(relevant)} potentially relevant indices:')
    print('')

    for idx in relevant[:30]:
        docs = idx.get('docs.count', '?')
        size = idx.get('store.size', '?')
        print(f\"  - {idx['index']:<50} ({docs:>10} docs, {size})\" )

    print('')
    print('=' * 80)
    print('')
    print('Next steps:')
    print('1. Identify which index contains your data')
    print('2. Search one UUID in that index to verify:')
    print('')
    print('   curl -k -u USERNAME:PASSWORD \\\\')
    print('     \"https://$HOST/INDEX_NAME/_search\" \\\\')
    print('     -H \"Content-Type: application/json\" \\\\')
    print('     -d \\'{\"query\":{\"term\":{\"uuid\":\"6ccd2597-7e9d-41b8-83d5-e2e79e51020a\"}},\"size\":1}\\'')
    print('')
    print('3. Update orion_mcp_client_chat.py line 47:')
    print('     self.index_pattern = \"your-index-pattern\"')

except json.JSONDecodeError as e:
    print('❌ Failed to parse JSON response')
    print(f'Error: {e}')
    sys.exit(1)
"

echo ""
