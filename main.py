#!/usr/bin/env python3
"""ROYCREW — AI-Powered Penetration Testing Assistant.

Usage:
    python main.py

Requires:
    - OpenAI API key in .env file
    - Python 3.10+
    - MCP tool servers (optional, configured via menu)
"""

import asyncio
import os
import sys

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from colorama import init as colorama_init

# Disable OpenAI Agents SDK tracing if available
try:
    from agents import set_tracing_disabled
    set_tracing_disabled(True)
except ImportError:
    pass


async def main():
    colorama_init()

    # Import MCP server classes
    try:
        from agents.mcp import MCPServerStdio, MCPServerSse
    except ImportError:
        MCPServerStdio = None
        MCPServerSse = None

    from core.pentest_agent import PentestAgent

    agent = PentestAgent(
        mcp_server_stdio_cls=MCPServerStdio,
        mcp_server_sse_cls=MCPServerSse,
    )
    await agent.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nExiting ROYCREW. Goodbye!")
        sys.exit(0)
