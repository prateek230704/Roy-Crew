# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

ROYCREW is an autonomous penetration testing agent that uses a local LLM (via LM Studio's OpenAI-compatible API) with MCP tool servers and a RAG knowledge base. It is designed for **authorized security testing only**.

## Running

```bash
# Install dependencies (Python 3.10+, uses venv/)
pip install -r requirements.txt

# Configure .env with LM Studio connection (see .env.example)
# Defaults: LM Studio at localhost:1234, qwen2.5-7b-instruct-1m model

# Run
python main.py
```

Requires LM Studio running locally with a model loaded. Also needs Node.js/npm for MCP tool servers.

## Architecture

**Entry point:** `main.py` → creates `PentestAgent` which orchestrates everything.

**Three operating modes** (selected from terminal menu):
1. **Interactive** — free-form chat with the LLM, supports `quit`, `clear`, `multi`, `report`, `pdf` commands
2. **Automated Workflows** — pre-built step sequences defined in `workflows/workflow_definitions.py` (recon, webapp, network, full)
3. **Agent Mode** — autonomous PTT (Pentesting Task Tree) loop in `core/agent_mode_controller.py`

**Key data flow:**
- `core/agent_runner.py` — all LLM calls go through `AgentRunner.run_query()`. Handles streaming, tool calls, retry logic for LM Studio errors, and automatic context trimming.
- `tools/mcp_manager.py` — connects to MCP servers defined in `mcp.json`, discovers tools, executes tool calls. Tools are exposed to the LLM as OpenAI-compatible function schemas.
- `core/task_tree_manager.py` — hierarchical task tree (`TaskNode` dataclass) for agent mode. Tasks have status, priority, risk level, findings, and vulnerabilities.
- `core/ptt_reasoning.py` — prompt engineering for the autonomous agent loop (task generation, selection, result analysis).
- `rag/knowledge_base.py` — `Kb` class loads text files from `knowledge/`, chunks them, generates embeddings via LM Studio, and does cosine similarity search. Results are injected into the system prompt.
- `ui/conversation_manager.py` — token-aware chat history with trimming (uses tiktoken via `core/model_manager.py`).

**Configuration:**
- `config/app_config.py` — singleton `AppConfig` that reads `.env` and creates the `AsyncOpenAI` client pointed at LM Studio.
- `config/constants.py` — system prompt, token limits (MAX_CONTEXT_TOKENS=32768, MAX_RESPONSE_TOKENS=4096), agent mode settings, UI strings.

**Reporting:**
- `reporting/generators.py` — markdown report generation for both interactive sessions and PTT results.
- `reporting/pdf_generator.py` — PDF report generation via reportlab.
- Reports saved to `reports/` directory with timestamps.

## Important Patterns

- The OpenAI client is configured to talk to **LM Studio locally**, not OpenAI's API. `AppConfig` sets `base_url` to LM Studio's endpoint.
- `AgentRunner` has aggressive retry and trimming logic because local LLMs (qwen2.5-7b) have limited effective context (~8-16K usable despite 1M theoretical). Individual messages are capped at 6000 chars, conversation history is trimmed to fit budget.
- Agent mode limits conversation history to 20 messages (`MAX_HISTORY_MESSAGES`) and stops after 3 consecutive failures.
- MCP tool servers are configured in `mcp.json` (stdio or SSE transport). The `configure_mcp.py` script auto-detects installed security tools.
- Vulnerability extraction in `agent_mode_controller.py` has a keyword-based fallback (`_extract_vulns_from_text`) for when the local LLM doesn't produce clean JSON.
- All async — uses `asyncio.run()` from main, `AsyncOpenAI` client throughout.

## MCP Tool Configuration

Tools are defined in `mcp.json` as an array of server configs. Each server has a name, transport type (stdio/sse), and connection details. Tools are auto-discovered at startup via `MCPManager.connect_all()`.
