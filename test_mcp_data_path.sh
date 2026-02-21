#!/bin/bash

export ES_SERVER='https://username:password@opensearch.example.com'

echo "=========================================="
echo "Testing MCP Data Path (No AI)"
echo "=========================================="
echo ""

# Test 1: Search UUID
echo "1. Testing search_by_uuid..."
python3 uuid_mcp_client.py search 6ccd2597-7e9d-41b8-83d5-e2e79e51020a | head -20
echo ""

# Test 2: Get metrics
echo "2. Testing get_uuid_metrics..."
python3 uuid_mcp_client.py metrics 6ccd2597-7e9d-41b8-83d5-e2e79e51020a | head -30
echo ""

# Test 3: Compare UUIDs
echo "3. Testing compare_uuids..."
python3 uuid_mcp_client.py compare 25e4439e-a477-4086-b0aa-1f3b833e52e7,6ccd2597-7e9d-41b8-83d5-e2e79e51020a | head -40
echo ""

echo "=========================================="
echo "✅ MCP Data Path Tests Complete!"
echo "=========================================="
