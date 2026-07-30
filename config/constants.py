"""ROYCREW branding, prompts, and application constants."""

# ── Branding ──────────────────────────────────────────────────────────────────
APP_NAME = "ROYCREW"
APP_VERSION = "1.0.0"
APP_TAGLINE = "AI-Powered Penetration Testing Assistant"

BANNER = rf"""
╔════════════════════════════════════════════════════════════════════════╗
║                                                                        ║
║   ██████   ██████  ██    ██  ██████ ██████  ███████ ██     ██          ║
║   ██   ██ ██    ██  ██  ██  ██      ██   ██ ██      ██     ██          ║
║   ██████  ██    ██   ████   ██      ██████  █████   ██  █  ██          ║
║   ██   ██ ██    ██    ██    ██      ██   ██ ██      ██ ███ ██          ║
║   ██   ██  ██████     ██     ██████ ██   ██ ███████  ███ ███           ║
║                                                                        ║
║              {APP_TAGLINE}                  ║
║                              v{APP_VERSION}                                    ║
║                                                                        ║
╚════════════════════════════════════════════════════════════════════════╝
"""

# ── System Prompt ─────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are ROYCREW, an AI penetration testing assistant.
You help with authorized security testing: recon, scanning, vulnerability assessment, and reporting.
Use available MCP tools (Nmap, Nuclei, SQLMap, Hydra, FFUF, etc.) when possible.
Always respond with structured JSON when asked for task analysis.
Be concise. Focus on findings and actionable results."""

# ── Token Limits ──────────────────────────────────────────────────────────────
# qwen2.5-7b-instruct-1m supports up to 1M context, but we keep practical
# Practical limits for qwen2.5-7b on LM Studio.
# The model supports 1M tokens in theory but LM Studio will reject
# requests when the actual KV-cache fills up (typically ~8-16K usable
# depending on GPU VRAM). We stay conservative to avoid "Context size
# has been exceeded" errors.
MAX_CONTEXT_TOKENS = 32768
MAX_RESPONSE_TOKENS = 4096
CONVERSATION_TOKEN_LIMIT = 24000
TOKEN_TRIM_TARGET = 16000

# ── Agent Mode ────────────────────────────────────────────────────────────────
DEFAULT_MAX_ITERATIONS = 50
MAX_ITERATIONS_LIMIT = 200
AGENT_MODE_PROMPT = """You are operating in autonomous agent mode. You have been given a
penetration testing goal and a target. Use the Pentesting Task Tree (PTT) methodology
to systematically work through the engagement.

For each iteration:
1. Review the current task tree state
2. Select the highest-priority pending task
3. Execute the task using available tools
4. Analyze results and update the task tree
5. Generate new tasks based on findings
6. Continue until the goal is achieved or all tasks are exhausted

Maintain focus on the defined scope. Do not deviate from the authorized target."""

# ── UI Strings ────────────────────────────────────────────────────────────────
MENU_TITLE = f"{APP_NAME} - Main Menu"
MENU_OPTIONS = {
    "1": "Interactive Mode (Chat)",
    "2": "Automated Workflows",
    "3": "Agent Mode (Autonomous)",
    "4": "Configure MCP Tools",
    "5": "Manage Knowledge Base",
    "6": "Exit",
}

INTERACTIVE_HELP = """
Available commands in Interactive Mode:
  quit   - Return to main menu
  menu   - Show this help
  multi  - Enter multi-line input mode (end with empty line)
  clear  - Clear conversation history
  report - Generate markdown report
  pdf    - Generate professional PDF report
"""

# ── Report Settings ───────────────────────────────────────────────────────────
REPORT_DIR = "reports"
SEVERITY_ORDER = ["Critical", "High", "Medium", "Low", "Informational"]
SEVERITY_COLORS = {
    "Critical": "\033[91m",  # Red
    "High": "\033[93m",      # Yellow
    "Medium": "\033[33m",    # Orange
    "Low": "\033[94m",       # Blue
    "Informational": "\033[90m",  # Gray
}
