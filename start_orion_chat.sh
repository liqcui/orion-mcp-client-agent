#!/bin/bash

# Orion MCP Chat Client Startup Script

echo "🚀 Starting Orion MCP Chat Client..."
echo ""

# Check if requirements are installed
echo "🔍 Checking dependencies..."
if ! python3 -c "import fastapi, langchain, langgraph" 2>/dev/null; then
    echo "   ⚠️  Some dependencies are missing"
    read -p "   Install dependencies now? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        source venv/bin/activate
        pip install -r requirements.txt
    else
        echo "   ❌ Dependencies required. Please run: pip install -r requirements.txt"
        exit 1
    fi
else
    echo "   ✅ Dependencies installed"
fi
echo ""

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  Warning: .env file not found!"
    echo "   Creating template .env file..."

    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo "   ✅ Created .env from .env.example"
    else
        cat > .env << 'EOF'
# OpenAI Configuration (Recommended)
OPENAI_API_KEY=sk-your-openai-api-key-here
BASE_URL=https://api.openai.com/v1
MODEL=gpt-4o-mini

# Google AI (Gemini) - Uncomment to use
# OPENAI_API_KEY=your-google-api-key
# BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
# MODEL=gemini-1.5-flash
EOF
        echo "   ✅ Created template .env file"
    fi

    echo ""
    echo "   📚 Edit .env with your API credentials"
    echo "   📖 See LLM_CONFIG_GUIDE.md for help"
    echo ""
fi

# Load environment variables
if [ -f ".env" ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Check if OPENAI_API_KEY is set
if [ -z "$OPENAI_API_KEY" ] || [ "$OPENAI_API_KEY" = "your-api-key-here" ]; then
    echo "❌ Error: OPENAI_API_KEY not configured in .env file"
    echo "   Please edit .env and set your API key"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Error: Virtual environment not found"
    echo "   Please create it with: python3 -m venv venv"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check if Orion MCP server is running
echo "🔍 Checking Orion MCP server connectivity..."
if curl -s http://localhost:3030/health > /dev/null 2>&1; then
    echo "   ✅ Orion MCP server is running"
else
    echo "   ⚠️  Warning: Orion MCP server not responding at http://localhost:3030"
    echo "   Make sure to start the server first:"
    echo "   cd /Users/liqcui/goproject/github.com/liqcui/orion-mcp"
    echo "   export ES_SERVER=https://your-opensearch-url"
    echo "   python3 orion_mcp.py"
    echo ""
    read -p "   Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo ""
echo "🎯 Starting chat server on http://0.0.0.0:8082"
echo ""
echo "📱 Access the UI in your browser:"
echo "   🌐 http://localhost:8082"
echo "   🌐 http://localhost:8082/ui"
echo ""
echo "📚 API Documentation:"
echo "   📖 http://localhost:8082/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Start the chat client
python3 orion_mcp_client_chat.py
