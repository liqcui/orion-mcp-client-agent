# LLM Configuration Guide

## Fixing the Google AI / Gemini Error

If you see this error:
```
ERROR: models/gemini-1.5-flash is not found for API version v1main
```

This means **Google's OpenAI-compatible endpoint has limited model support**. The solution is to use the **native Google AI SDK** instead.

### Step 1: Install Google AI SDK

```bash
source venv/bin/activate
pip install langchain-google-genai
```

### Step 2: Use the Correct Configuration

**✅ RECOMMENDED: Native Google AI SDK**
```bash
OPENAI_API_KEY=your-google-api-key
USE_GOOGLE_NATIVE=true
MODEL=gemini-1.5-flash
```

**Available Gemini Models (Native SDK):**
- `gemini-1.5-flash` - Fast and efficient ⭐ **Recommended**
- `gemini-1.5-pro` - Most capable, better reasoning
- `gemini-2.0-flash-exp` - Experimental (only works with native SDK)
- `gemini-pro` - Legacy model

**Why Native SDK?**
- ✅ Supports ALL Gemini models (including experimental ones)
- ✅ Better performance and reliability
- ✅ Direct integration with Google AI
- ✅ No `models/` prefix issues

**Alternative: OpenAI-Compatible Endpoint (Not Recommended)**
```bash
# Only basic models work - NOT RECOMMENDED
OPENAI_API_KEY=your-google-api-key
BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
MODEL=gemini-pro  # Very limited model support
USE_GOOGLE_NATIVE=false
```

### Step 3: Update Your `.env` File

```bash
cd /Users/liqcui/goproject/github.com/liqcui/orion_mcp_client

# Edit .env file
cat > .env << 'EOF'
OPENAI_API_KEY=your-actual-google-api-key-here
BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
MODEL=gemini-1.5-flash
EOF
```

### Step 4: Restart the Server

```bash
# Stop the current server (Ctrl+C)
# Then restart
./start_chat_client.sh
```

## Alternative: Use OpenAI Instead

If you have an OpenAI API key, you can use that instead:

```bash
cat > .env << 'EOF'
OPENAI_API_KEY=sk-your-openai-api-key-here
BASE_URL=https://api.openai.com/v1
MODEL=gpt-4o-mini
EOF
```

**OpenAI Models:**
- `gpt-4o-mini` - Fast and cost-effective ⭐ **Recommended**
- `gpt-4o` - Most capable
- `gpt-4-turbo` - Good balance
- `gpt-3.5-turbo` - Fastest and cheapest

## Getting API Keys

### Google AI Studio
1. Go to https://makersuite.google.com/app/apikey
2. Click "Create API Key"
3. Copy the key and use it as `OPENAI_API_KEY`

### OpenAI
1. Go to https://platform.openai.com/api-keys
2. Click "Create new secret key"
3. Copy the key (starts with `sk-`)

## Configuration Examples

### Example 1: Google Gemini 1.5 Flash (Fast & Free Tier)
```bash
OPENAI_API_KEY=AIzaSyXXXXXXXXXXXXXXXXXXXXXXXX
BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
MODEL=gemini-1.5-flash
```

### Example 2: OpenAI GPT-4o-mini (Balanced)
```bash
OPENAI_API_KEY=sk-proj-XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
BASE_URL=https://api.openai.com/v1
MODEL=gpt-4o-mini
```

### Example 3: Local Ollama (Free, Offline)
```bash
OPENAI_API_KEY=ollama
BASE_URL=http://localhost:11434/v1
MODEL=llama2
```

First, install and run Ollama:
```bash
# Install Ollama from https://ollama.ai
ollama pull llama2
ollama serve
```

## Troubleshooting

### Error: "404 Not Found"
- **Cause**: Wrong model name or BASE_URL
- **Solution**: Check the model name matches the provider's API

### Error: "401 Unauthorized"
- **Cause**: Invalid API key
- **Solution**: Verify your API key is correct and active

### Error: "429 Too Many Requests"
- **Cause**: Rate limit exceeded
- **Solution**: Wait a few seconds or upgrade your plan

### Error: "Connection refused"
- **Cause**: BASE_URL is wrong or service is down
- **Solution**: Verify the URL and check if the service is running

## Model Selection Guide

### For Performance Analysis (Our Use Case)

**Best Choice: Google Gemini 1.5 Flash**
- ✅ Fast response times
- ✅ Good reasoning capabilities
- ✅ Free tier available
- ✅ Handles technical analysis well

```bash
MODEL=gemini-1.5-flash
```

**Alternative: OpenAI GPT-4o-mini**
- ✅ Excellent performance
- ✅ Reliable and stable
- ✅ Good for production
- 💰 Costs $0.15/$0.60 per 1M tokens (input/output)

```bash
MODEL=gpt-4o-mini
```

**For Local/Offline: Ollama**
- ✅ Completely free
- ✅ No internet required
- ✅ Privacy (data stays local)
- ⚠️ Requires good hardware
- ⚠️ Slower than cloud models

```bash
MODEL=llama2
```

## Verifying Your Configuration

Test if your configuration works:

```bash
# Check .env file
cat .env

# Start the server
./start_chat_client.sh

# In another terminal, test the API
curl -X POST http://localhost:8082/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello, test message",
    "conversation_id": "test"
  }'
```

If you see a response without errors, your configuration is correct!

## Quick Reference

| Provider | BASE_URL | Example MODEL |
|----------|----------|---------------|
| **Google AI** | `https://generativelanguage.googleapis.com/v1beta/openai/` | `gemini-1.5-flash` |
| **OpenAI** | `https://api.openai.com/v1` | `gpt-4o-mini` |
| **Azure OpenAI** | `https://your-resource.openai.azure.com/...` | `gpt-4` |
| **Ollama** | `http://localhost:11434/v1` | `llama2` |
| **LM Studio** | `http://localhost:1234/v1` | `local-model` |

---

**Need help?** Check the `.env.example` file for more configuration templates!
