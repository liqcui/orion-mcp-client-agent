#!/bin/bash

echo "======================================"
echo "Orion MCP AI Agent - Startup"
echo "======================================"
echo ""

# Check OPENAI_API_KEY
if [ -z "$OPENAI_API_KEY" ]; then
    echo "❌ OPENAI_API_KEY not set"
    echo ""
    echo "Please set it:"
    echo "  export OPENAI_API_KEY=sk-your-openai-api-key"
    echo ""
    echo "Or use Google AI:"
    echo "  export OPENAI_API_KEY=your-google-api-key"
    echo "  export BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/"
    echo "  export MODEL=gemini-1.5-flash"
    echo ""
    exit 1
fi

echo "✅ OPENAI_API_KEY is set"

# Check MCP_SERVER_URL
if [ -z "$MCP_SERVER_URL" ]; then
    echo "ℹ️  Using default MCP server: http://localhost:3030"
    export MCP_SERVER_URL="http://localhost:3030"
else
    echo "✅ MCP Server: $MCP_SERVER_URL"
fi

# Check MODEL
if [ -z "$MODEL" ]; then
    echo "ℹ️  Using default model: gpt-4o-mini"
    export MODEL="gpt-4o-mini"
else
    echo "✅ Model: $MODEL"
fi

echo ""
echo "Starting Orion MCP AI Agent..."
echo ""

# Start the agent
python3 orion_mcp_agent.py
