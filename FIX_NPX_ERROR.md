# Fix: npx Not Found Error

## Error Message
```
❌ Error: [Errno 2] No such file or directory: 'npx'
FileNotFoundError: [Errno 2] No such file or directory: 'npx'
```

## Root Cause

The `orion_mcp_remote_client_npx.py` client requires **Node.js** and **npx** to be installed, which are not Python packages and cannot be installed via `pip`.

## ✅ SOLUTION: Use the SSE Client Instead

We provide a **pure Python client** that doesn't require Node.js!

### Step 1: Use the SSE Client

Replace this:
```python
from orion_mcp_remote_client_npx import OrionMCPClient  # ❌ Requires npx
```

With this:
```python
from orion_mcp_remote_client_sse import OrionMCPClient  # ✅ Pure Python
```

### Step 2: Update Your Test File

If you're running `test_metrics_query_demo.py`, update it:

```python
#!/usr/bin/env python3
"""Demonstration using SSE client (NO npx required)"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

# Use SSE client - NO npx required!
from orion_mcp_remote_client_sse import OrionMCPClient  # ← Changed this line


async def demo():
    print("Testing with SSE client (no npx needed)")

    remote_url = "http://your-orion-mcp-server.example.com/mcp"
    client = OrionMCPClient(remote_url)

    try:
        # List tools
        tools = await client.list_tools()
        print(f"Found {len(tools)} tools")

        # Check for regressions
        result = await client.has_openshift_regressed("4.19", "60")
        print(result)

    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(demo())
```

### Step 3: Run the SSE Test

```bash
python3 test_remote_sse_client.py
```

This should work without any npx/Node.js installation!

## Comparison: Two Client Options

| Client | File | Requires Node.js? | Status |
|--------|------|-------------------|--------|
| **SSE Client (Recommended)** | `orion_mcp_remote_client_sse.py` | ❌ No | ✅ Works everywhere |
| **npx Client** | `orion_mcp_remote_client_npx.py` | ✅ Yes | ⚠️ Requires Node.js |

## What's Already in requirements.txt

All Python packages needed for the SSE client are **already included**:

```txt
mcp>=1.12.0           # MCP framework
httpx>=0.27.1         # HTTP client
httpx-sse>=0.4.0      # SSE support
anyio>=4.5.0          # Async I/O
pydantic>=2.11.0      # Data validation
```

**No additional packages needed!**

## If You Really Need the npx Client

Only install Node.js if you specifically need the npx bridge client:

### RHEL/CentOS/Fedora
```bash
sudo dnf install nodejs
npx --version  # Verify installation
```

### Ubuntu/Debian
```bash
sudo apt install nodejs npm
npx --version  # Verify installation
```

### macOS
```bash
brew install node
npx --version  # Verify installation
```

But honestly, **just use the SSE client** - it's simpler!

## Quick Test

Test the SSE client with this one-liner:

```bash
python3 -c "
import asyncio
from orion_mcp_remote_client_sse import OrionMCPClient

async def test():
    client = OrionMCPClient('http://your-orion-mcp-server.example.com/mcp')
    try:
        tools = await client.list_tools()
        print(f'✅ Connected! Found {len(tools)} tools')
    finally:
        await client.disconnect()

asyncio.run(test())
"
```

## Summary

✅ **Problem Solved**: Use `orion_mcp_remote_client_sse.py` instead of `orion_mcp_remote_client_npx.py`

✅ **No Node.js Required**: Pure Python solution

✅ **No Additional Packages**: Everything is in requirements.txt

✅ **Same Functionality**: Both clients provide identical features

---

**Recommended**: Always use the SSE client unless you have a specific reason to use the npx bridge.
