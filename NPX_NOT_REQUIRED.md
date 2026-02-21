# Connection Methods - No npx Required!

## Problem

The error `[Errno 2] No such file or directory: 'npx'` occurs because:
- `orion_mcp_remote_client_npx.py` requires Node.js and npx to be installed
- Many systems don't have Node.js/npx available

## Solution: Use SSE Client (No npx Required!)

We provide **two client implementations**:

### Option 1: SSE Client (Recommended - No npx needed) ✅

**File**: `orion_mcp_remote_client_sse.py`

**Requirements**:
- ✅ Pure Python - no Node.js needed
- ✅ Works with Python 3.11+
- ✅ Only requires Python packages from requirements.txt

**Usage**:
```python
from orion_mcp_remote_client_sse import OrionMCPClient

client = OrionMCPClient("http://your-orion-mcp-server.example.com/mcp")

try:
    # Works without npx!
    result = await client.has_openshift_regressed("4.19", "60")
    print(result)
finally:
    await client.disconnect()
```

### Option 2: npx Bridge Client (Requires Node.js)

**File**: `orion_mcp_remote_client_npx.py`

**Requirements**:
- ❌ Requires Node.js and npx to be installed
- Only use if you already have Node.js

**Installation** (if you choose this method):
```bash
# Install Node.js first
# On RHEL/CentOS:
sudo dnf install nodejs

# On Ubuntu/Debian:
sudo apt install nodejs npm

# Verify npx is available
npx --version
```

## Comparison

| Feature | SSE Client | npx Client |
|---------|-----------|------------|
| **Requires Node.js** | ❌ No | ✅ Yes |
| **Pure Python** | ✅ Yes | ❌ No |
| **Connection Method** | Direct SSE | npx mcp-remote bridge |
| **Setup Complexity** | Simple | Complex |
| **Recommended** | ✅ Yes | ❌ Only if you have Node.js |

## Quick Fix for Your Error

Replace imports in your test files:

**Before** (causes npx error):
```python
from orion_mcp_remote_client_npx import OrionMCPClient
```

**After** (no npx needed):
```python
from orion_mcp_remote_client_sse import OrionMCPClient
```

## Updated Test Files

I'll create updated test files that use the SSE client (no npx required).

## Why Two Implementations?

- **SSE Client**: Direct connection, simpler, no external dependencies
- **npx Client**: Uses mcp-remote protocol bridge (required for some server configurations)

Most users should use the **SSE client** unless their specific server setup requires the npx bridge.

## Requirements

The SSE client only needs Python packages (already in requirements.txt):
```
mcp>=1.0.0
httpx>=0.27.0
```

No Node.js, no npx, no additional system packages!
