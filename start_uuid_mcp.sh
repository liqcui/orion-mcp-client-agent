#!/bin/bash

echo "UUID Metrics MCP Server - Startup"
echo "=================================="
echo ""

# Check ES_SERVER
if [ -z "$ES_SERVER" ]; then
    echo "❌ ES_SERVER not set"
    echo ""
    echo "Please set it:"
    echo "  export ES_SERVER=https://username:password@opensearch.example.com"
    echo ""
    exit 1
fi

echo "✅ ES_SERVER: $ES_SERVER"

# Check if custom index pattern is set
if [ -z "$ES_INDEX_PATTERN" ]; then
    echo "ℹ️  Using default index pattern: *kube-burner*,*ripsaw*,*perf*"
else
    echo "✅ Custom index pattern: $ES_INDEX_PATTERN"
fi

echo ""
echo "Starting UUID Metrics MCP Server..."
echo ""

# Start the server
python3 es_uuid_metrics_mcp_server.py
