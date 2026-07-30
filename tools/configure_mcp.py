"""Interactive MCP tool server configuration for ROYCREW."""

import json
import os
import shutil

from colorama import Fore, Style


# Known security tool MCP server configurations
KNOWN_TOOLS = {
    "nmap": {
        "name": "nmap",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/nmap-server"],
        "description": "Network port scanning and service detection",
    },
    "nuclei": {
        "name": "nuclei",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/nuclei-server"],
        "description": "Vulnerability scanning with templates",
    },
    "sqlmap": {
        "name": "sqlmap",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/sqlmap-server"],
        "description": "Automated SQL injection testing",
    },
    "hydra": {
        "name": "hydra",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/hydra-server"],
        "description": "Network authentication brute forcing",
    },
    "ffuf": {
        "name": "ffuf",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/ffuf-server"],
        "description": "Web fuzzer for directory and parameter discovery",
    },
    "masscan": {
        "name": "masscan",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/masscan-server"],
        "description": "High-speed port scanning",
    },
    "httpx": {
        "name": "httpx",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/httpx-server"],
        "description": "HTTP probing and technology detection",
    },
    "katana": {
        "name": "katana",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/katana-server"],
        "description": "Web crawling and spidering",
    },
    "amass": {
        "name": "amass",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/amass-server"],
        "description": "Attack surface mapping and subdomain enumeration",
    },
    "arjun": {
        "name": "arjun",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/arjun-server"],
        "description": "HTTP parameter discovery",
    },
    "assetfinder": {
        "name": "assetfinder",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/assetfinder-server"],
        "description": "Subdomain discovery",
    },
    "alterx": {
        "name": "alterx",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/alterx-server"],
        "description": "Subdomain wordlist generation",
    },
    "shuffledns": {
        "name": "shuffledns",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/shuffledns-server"],
        "description": "DNS brute forcing and resolution",
    },
    "ssl-scanner": {
        "name": "ssl-scanner",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/ssl-scanner-server"],
        "description": "SSL/TLS certificate and configuration analysis",
    },
    "metasploit": {
        "name": "metasploit",
        "transport": "stdio",
        "command": "uv",
        "args": ["run", "mcp-metasploit"],
        "description": "Metasploit Framework integration",
    },
    "wayback-urls": {
        "name": "wayback-urls",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/wayback-server"],
        "description": "Wayback Machine URL retrieval",
    },
    "cert-transparency": {
        "name": "cert-transparency",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/cert-transparency-server"],
        "description": "Certificate transparency log search",
    },
    "scout-suite": {
        "name": "scout-suite",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@mcp/scoutsuite-server"],
        "description": "Cloud security auditing (AWS, Azure, GCP)",
    },
}


def _check_tool_available(tool_name: str) -> bool:
    """Check if a security tool binary is available on PATH."""
    return shutil.which(tool_name) is not None


async def configure_mcp_interactive(mcp_manager):
    """Interactive tool configuration wizard."""
    print(f"\n{Fore.CYAN}{'='*50}")
    print("  ROYCREW MCP Tool Configuration")
    print(f"{'='*50}{Style.RESET_ALL}\n")

    # Show available tools and their status
    print(f"{Fore.YELLOW}Available Security Tools:{Style.RESET_ALL}\n")

    tool_list = list(KNOWN_TOOLS.items())
    for i, (key, tool) in enumerate(tool_list, 1):
        available = _check_tool_available(key)
        status = (
            f"{Fore.GREEN}[installed]{Style.RESET_ALL}"
            if available
            else f"{Fore.RED}[not found]{Style.RESET_ALL}"
        )
        print(f"  {i:2d}. {tool['name']:20s} - {tool['description']} {status}")

    # Load current config
    current_config = mcp_manager._load_config()
    current_servers = {
        s["name"] for s in current_config.get("servers", [])
    }

    if current_servers:
        print(
            f"\n{Fore.GREEN}Currently configured: "
            f"{', '.join(current_servers)}{Style.RESET_ALL}"
        )

    print(f"\n{Fore.YELLOW}Options:{Style.RESET_ALL}")
    print("  a - Add all available tools")
    print("  s - Select specific tools (comma-separated numbers)")
    print("  c - Add custom MCP server")
    print("  r - Remove a tool")
    print("  q - Back to main menu")

    choice = input(f"\n{Fore.GREEN}Choice: {Style.RESET_ALL}").strip().lower()

    if choice == "a":
        servers = []
        for key, tool in KNOWN_TOOLS.items():
            server_entry = {
                "name": tool["name"],
                "transport": tool["transport"],
                "command": tool["command"],
                "args": tool["args"],
            }
            servers.append(server_entry)
        config = {"servers": servers}
        mcp_manager.save_config(config)
        print(
            f"{Fore.GREEN}[✓] Added {len(servers)} tool servers.{Style.RESET_ALL}"
        )

    elif choice == "s":
        selection = input("Enter tool numbers (e.g., 1,3,5): ").strip()
        try:
            indices = [int(x.strip()) - 1 for x in selection.split(",")]
            servers = current_config.get("servers", [])

            for idx in indices:
                if 0 <= idx < len(tool_list):
                    key, tool = tool_list[idx]
                    server_entry = {
                        "name": tool["name"],
                        "transport": tool["transport"],
                        "command": tool["command"],
                        "args": tool["args"],
                    }
                    # Avoid duplicates
                    if tool["name"] not in {s["name"] for s in servers}:
                        servers.append(server_entry)

            config = {"servers": servers}
            mcp_manager.save_config(config)
            print(
                f"{Fore.GREEN}[✓] Configuration updated.{Style.RESET_ALL}"
            )
        except (ValueError, IndexError):
            print(f"{Fore.RED}Invalid selection.{Style.RESET_ALL}")

    elif choice == "c":
        name = input("Server name: ").strip()
        transport = input("Transport (stdio/sse): ").strip()
        if transport == "stdio":
            command = input("Command: ").strip()
            args = input("Args (comma-separated): ").strip().split(",")
            args = [a.strip() for a in args if a.strip()]
            server_entry = {
                "name": name,
                "transport": "stdio",
                "command": command,
                "args": args,
            }
        elif transport == "sse":
            url = input("SSE URL: ").strip()
            server_entry = {
                "name": name,
                "transport": "sse",
                "url": url,
            }
        else:
            print(f"{Fore.RED}Invalid transport.{Style.RESET_ALL}")
            return

        servers = current_config.get("servers", [])
        servers.append(server_entry)
        mcp_manager.save_config({"servers": servers})
        print(f"{Fore.GREEN}[✓] Custom server added.{Style.RESET_ALL}")

    elif choice == "r":
        servers = current_config.get("servers", [])
        if not servers:
            print("No servers to remove.")
            return
        for i, s in enumerate(servers, 1):
            print(f"  {i}. {s['name']}")
        idx = input("Remove number: ").strip()
        try:
            idx = int(idx) - 1
            if 0 <= idx < len(servers):
                removed = servers.pop(idx)
                mcp_manager.save_config({"servers": servers})
                print(
                    f"{Fore.GREEN}[✓] Removed {removed['name']}"
                    f"{Style.RESET_ALL}"
                )
        except (ValueError, IndexError):
            print(f"{Fore.RED}Invalid selection.{Style.RESET_ALL}")

    elif choice == "q":
        return

    # Reconnect with new config
    await mcp_manager.disconnect_all()
    await mcp_manager.connect_all()
