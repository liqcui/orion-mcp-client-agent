# Changelog - Orion MCP Client Updates

## Latest Changes (2026-02-20)

### 🌐 Dynamic URL Support (Latest)

**What Changed:**
The web UI now uses **relative URLs** instead of hardcoded server addresses, making it portable across all environments.

**Before:**
```javascript
const API_BASE = 'http://localhost:8082';  // Hardcoded
fetch(`${API_BASE}/chat/stream`)
```

**After:**
```javascript
// Relative URLs - works everywhere!
fetch('/chat/stream')
```

**Benefits:**
- ✅ Works on any hostname/IP
- ✅ Works on any port
- ✅ Production ready (no config needed)
- ✅ Docker/Kubernetes compatible
- ✅ Reverse proxy friendly
- ✅ Matches reference implementation

---

### ✨ Simplified Web UI Access

**What Changed:**
The web UI is now served **directly from the FastAPI server** - no need for a separate HTTP server!

**Before:**
```bash
# Had to run two servers
python3 orion_mcp_client_chat.py          # Terminal 1
python3 -m http.server 8000                # Terminal 2
# Then open http://localhost:8000/orion_mcp_chat_ui.html
```

**After:**
```bash
# Just one server!
./start_chat_client.sh
# Then open http://localhost:8082
```

### 🔧 Technical Changes

1. **Added HTML serving endpoints** in `orion_mcp_client_chat.py`:
   - `GET /` - Serves the chat UI
   - `GET /ui` - Alternative path for the chat UI
   - Uses `FileResponse` to serve the HTML file directly

2. **Updated startup script** (`start_chat_client.sh`):
   - Removed HTTP server instructions
   - Simplified access instructions
   - Shows both `/` and `/ui` paths

3. **Updated all documentation**:
   - `QUICKSTART.md` - Simplified Step 5
   - `CHAT_CLIENT_README.md` - Updated web UI access section
   - `SETUP_SUMMARY.md` - Updated quick start instructions
   - Removed references to `python3 -m http.server`

### 📦 Combined Requirements

**What Changed:**
Merged two separate requirements files into one.

**Before:**
```bash
pip install -r orion_mcp_client_requirements.txt       # Basic client
pip install -r orion_mcp_client_chat_requirements.txt  # Chat interface
```

**After:**
```bash
pip install -r requirements.txt  # Everything in one file!
```

### 🐛 Bug Fixes

1. **Fixed import error** (from initial setup):
   - Changed: `from mcp.client.streamablehttp`
   - To: `from mcp.client.streamable_http` ✅

2. **Fixed parameter format** (from initial setup):
   - Changed: `{"params": {...}}`
   - To: `{"request": {...}}` ✅

3. **Enhanced error handling**:
   - Better JSON parsing errors
   - More informative debug messages
   - Handles empty responses gracefully

## Access Points Summary

### Web UI
- **Primary**: http://localhost:8082
- **Alternative**: http://localhost:8082/ui

### API Endpoints
- **Health Check**: http://localhost:8082/api/mcp/health
- **List Tools**: http://localhost:8082/api/tools
- **Chat Stream**: http://localhost:8082/chat/stream
- **Chat Simple**: http://localhost:8082/chat
- **API Docs**: http://localhost:8082/docs

## Migration Guide

If you were using the old setup with two separate servers:

### Old Way ❌
```bash
# Terminal 1
python3 orion_mcp_client_chat.py

# Terminal 2
python3 -m http.server 8000

# Browser
http://localhost:8000/orion_mcp_chat_ui.html
```

### New Way ✅
```bash
# Single terminal
./start_chat_client.sh

# Browser
http://localhost:8082
```

## Benefits

1. **Simpler Setup** - Only one server to manage
2. **Fewer Steps** - No need to run a separate HTTP server
3. **Better Integration** - UI and API on the same port
4. **Easier Deployment** - Single process to containerize/deploy
5. **Consistent URLs** - Everything on `localhost:8082`

## Architecture

```
┌─────────────────────────────────────┐
│   Browser (http://localhost:8082)   │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│         FastAPI Server (8082)        │
├─────────────────────────────────────┤
│  GET /          → HTML UI           │
│  GET /ui        → HTML UI           │
│  GET /docs      → API Docs          │
│  POST /chat/*   → Chat Endpoints    │
│  GET /api/*     → API Endpoints     │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│    LangGraph Agent + MCP Client     │
└─────────────────────────────────────┘
```

## Files Modified

### Code Changes
- ✅ `orion_mcp_client.py` - Fixed imports and parameter handling
- ✅ `orion_mcp_client_chat.py` - Added HTML serving endpoints

### Requirements
- ✅ `requirements.txt` - New combined file (created)
- ❌ `orion_mcp_client_requirements.txt` - Removed (merged)
- ❌ `orion_mcp_client_chat_requirements.txt` - Removed (merged)

### Scripts
- ✅ `start_chat_client.sh` - Updated access instructions

### Documentation
- ✅ `README.md` - Updated requirements reference
- ✅ `CHAT_CLIENT_README.md` - Updated web UI access section
- ✅ `QUICKSTART.md` - Simplified Step 5
- ✅ `SETUP_SUMMARY.md` - Updated throughout
- ✅ `CHANGES.md` - This file (new)

## What's Next

Everything is ready to use! Just:

1. Start the Orion MCP server
2. Configure your `.env` file
3. Run `./start_chat_client.sh`
4. Open http://localhost:8082
5. Start asking questions!

---

**Version**: 1.0.1
**Date**: 2026-02-20
**Status**: ✅ Production Ready
