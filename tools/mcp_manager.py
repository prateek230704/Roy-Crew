"""MCP (Model Context Protocol) server manager for ROYCREW."""

import json
import os
from typing import Any, Optional

from colorama import Fore, Style


class MCPManager:
    """Manages connections to MCP tool servers."""

    def __init__(self, stdio_cls=None, sse_cls=None):
        self.stdio_cls = stdio_cls
        self.sse_cls = sse_cls
        self.servers: dict[str, Any] = {}
        self.tools: dict[str, dict] = {}
        self.config_path = os.path.join(
            os.path.dirname(__file__), "..", "mcp.json"
        )

    def _load_config(self) -> dict:
        """Load MCP server configuration from mcp.json."""
        if not os.path.isfile(self.config_path):
            return {"servers": []}
        try:
            with open(self.config_path, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {"servers": []}

    def save_config(self, config: dict):
        """Save MCP server configuration to mcp.json."""
        with open(self.config_path, "w") as f:
            json.dump(config, f, indent=2)

    async def connect_all(self):
        """Connect to all configured MCP servers."""
        config = self._load_config()
        servers = config.get("servers", [])

        if not servers:
            print(
                f"{Fore.YELLOW}[!] No MCP servers configured. "
                f"Use option 4 to configure tools.{Style.RESET_ALL}"
            )
            return

        for server_config in servers:
            name = server_config.get("name", "unknown")
            transport = server_config.get("transport", "stdio")

            try:
                if transport == "stdio" and self.stdio_cls:
                    server = self.stdio_cls(
                        name=name,
                        params={
                            "command": server_config.get("command", ""),
                            "args": server_config.get("args", []),
                            "env": server_config.get("env", {}),
                        },
                    )
                elif transport == "sse" and self.sse_cls:
                    server = self.sse_cls(
                        name=name,
                        params={
                            "url": server_config.get("url", ""),
                        },
                    )
                else:
                    print(
                        f"{Fore.YELLOW}[!] Unsupported transport "
                        f"'{transport}' for {name}{Style.RESET_ALL}"
                    )
                    continue

                self.servers[name] = server
                print(
                    f"{Fore.GREEN}[✓] Connected to MCP server: "
                    f"{name}{Style.RESET_ALL}"
                )

                # Discover tools from this server
                await self._discover_tools(name, server)

            except Exception as e:
                print(
                    f"{Fore.RED}[✗] Failed to connect to {name}: "
                    f"{e}{Style.RESET_ALL}"
                )

    async def _discover_tools(self, server_name: str, server):
        """Discover available tools from an MCP server."""
        try:
            tools_list = await server.list_tools()
            for tool in tools_list:
                tool_name = tool.name if hasattr(tool, "name") else str(tool)
                self.tools[tool_name] = {
                    "server": server_name,
                    "description": (
                        tool.description
                        if hasattr(tool, "description")
                        else ""
                    ),
                    "schema": (
                        tool.inputSchema
                        if hasattr(tool, "inputSchema")
                        else {}
                    ),
                }
            print(
                f"  └─ Discovered {len(tools_list)} tools from {server_name}"
            )
        except Exception as e:
            print(
                f"{Fore.YELLOW}  └─ Could not discover tools from "
                f"{server_name}: {e}{Style.RESET_ALL}"
            )

    async def disconnect_all(self):
        """Disconnect all MCP servers."""
        for name, server in self.servers.items():
            try:
                if hasattr(server, "close"):
                    await server.close()
                elif hasattr(server, "disconnect"):
                    await server.disconnect()
            except Exception:
                pass
        self.servers.clear()
        self.tools.clear()

    async def get_tools_schema(self) -> Optional[list[dict]]:
        """Get OpenAI-compatible tool schemas for all available tools."""
        if not self.tools:
            return None

        schemas = []
        for tool_name, tool_info in self.tools.items():
            schema = {
                "type": "function",
                "function": {
                    "name": tool_name,
                    "description": tool_info.get("description", ""),
                    "parameters": tool_info.get("schema", {"type": "object"}),
                },
            }
            schemas.append(schema)

        return schemas if schemas else None

    async def execute_tool(self, tool_name: str, arguments: dict) -> str:
        """Execute a tool via its MCP server."""
        if tool_name not in self.tools:
            return f"Error: Tool '{tool_name}' not found."

        tool_info = self.tools[tool_name]
        server_name = tool_info["server"]
        server = self.servers.get(server_name)

        if not server:
            return f"Error: Server '{server_name}' not connected."

        try:
            result = await server.call_tool(tool_name, arguments)

            # Extract text content from result
            if hasattr(result, "content"):
                texts = []
                for item in result.content:
                    if hasattr(item, "text"):
                        texts.append(item.text)
                    else:
                        texts.append(str(item))
                return "\n".join(texts)

            return str(result)

        except Exception as e:
            return f"Error executing {tool_name}: {e}"

    def list_available_tools(self) -> list[str]:
        """List all available tool names."""
        return list(self.tools.keys())

    def get_tool_info(self, tool_name: str) -> Optional[dict]:
        """Get information about a specific tool."""
        return self.tools.get(tool_name)
