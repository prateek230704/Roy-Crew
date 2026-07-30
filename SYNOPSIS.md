# ROYCREW - AI-Powered Autonomous Penetration Testing Agent

## Project Synopsis

---

### 1. Introduction

**ROYCREW** is an AI-powered autonomous penetration testing agent that leverages a locally-hosted Large Language Model (LLM) to perform authorized security assessments. The system integrates a local LLM (Qwen 2.5 7B via LM Studio), the Model Context Protocol (MCP) for tool orchestration, and a Retrieval-Augmented Generation (RAG) knowledge base to automate and assist in penetration testing workflows. The project demonstrates the practical application of modern AI techniques to the domain of cybersecurity, enabling both guided and fully autonomous security testing through natural language interaction.

---

### 2. Problem Statement

Traditional penetration testing is a highly skilled, labor-intensive process that requires deep expertise across networking, web application security, and system administration. Security professionals must manually select tools, interpret results, and chain findings together to discover vulnerabilities. This process is time-consuming, error-prone, and difficult to scale. There is a need for intelligent automation that can assist security professionals by reasoning about targets, selecting appropriate tools, analyzing results, and autonomously driving the testing process while maintaining human oversight.

---

### 3. Objectives

1. Develop an AI agent capable of autonomously planning and executing penetration testing tasks using a hierarchical task tree methodology.
2. Integrate industry-standard security tools (Nmap, Nuclei, SQLMap, Hydra, etc.) via the Model Context Protocol for seamless tool orchestration.
3. Implement a RAG-based knowledge base to provide the LLM with domain-specific security expertise during testing.
4. Support three operating modes -- Interactive, Automated Workflows, and Autonomous Agent Mode -- to serve varying levels of user expertise and oversight requirements.
5. Generate professional penetration testing reports in Markdown and PDF formats with vulnerability severity classification and remediation guidance.
6. Ensure all operations run locally using open-source models, preserving data privacy and eliminating dependency on cloud-based AI services.

---

### 4. System Architecture

#### 4.1 High-Level Architecture

```
                        +-------------------+
                        |    User (CLI)     |
                        +--------+----------+
                                 |
                        +--------v----------+
                        |   PentestAgent    |
                        |  (Orchestrator)   |
                        +--------+----------+
                                 |
              +------------------+------------------+
              |                  |                  |
    +---------v------+  +--------v--------+  +------v---------+
    |  Interactive   |  |   Workflow      |  |  Agent Mode    |
    |    Mode        |  |   Engine        |  |  Controller    |
    +---------+------+  +--------+--------+  +------+---------+
              |                  |                  |
              +------------------+------------------+
                                 |
                        +--------v----------+
                        |   AgentRunner     |
                        | (LLM Interface)   |
                        +--------+----------+
                                 |
              +------------------+------------------+
              |                  |                  |
    +---------v------+  +--------v--------+  +------v---------+
    |  LM Studio     |  |  MCP Manager    |  |  RAG Knowledge |
    | (Local LLM)    |  | (Tool Servers)  |  |     Base       |
    +----------------+  +--------+--------+  +----------------+
                                 |
                    +------------+------------+
                    |    |    |    |    |    |
                  Nmap Nuclei SQLMap Hydra FFUF ...
                    (18 Security Tools)
```

#### 4.2 Module Description

| Module | Purpose |
|--------|---------|
| `config/` | Application configuration, environment variables, LM Studio client initialization (Singleton pattern), system prompts, and token budget constants |
| `core/` | Core agent logic -- LLM query execution with streaming, retry, and context trimming; autonomous task tree loop; hierarchical task management (TaskNode dataclass); prompt engineering for agent reasoning |
| `tools/` | MCP server connection management (stdio/SSE transports), tool discovery, tool execution, and interactive tool configuration with auto-detection of 18 security tools |
| `rag/` | Document loading, chunking (500 words, 50-word overlap), embedding generation via LM Studio, and cosine similarity-based semantic search |
| `ui/` | Terminal menu system and token-aware conversation history management with automatic trimming |
| `workflows/` | Four predefined penetration testing workflow templates (Reconnaissance, Web Application, Network Infrastructure, Full Pentest) and sequential step execution engine |
| `reporting/` | Markdown and PDF report generation with professional formatting, severity color coding, vulnerability tables, executive summaries, and remediation recommendations |
| `knowledge/` | RAG knowledge base documents covering pentesting methodology, web vulnerabilities, common CVEs, Nmap reference, and attack vectors |

---

### 5. Technology Stack

| Category | Technology | Purpose |
|----------|-----------|---------|
| Programming Language | Python 3.10+ | Core application development |
| LLM Inference | LM Studio | Local LLM hosting with OpenAI-compatible API |
| Language Model | Qwen 2.5 7B Instruct (1M) | Natural language understanding and reasoning |
| Embedding Model | Nomic Embed Text v1.5 | Document vectorization for RAG |
| LLM Client | AsyncOpenAI SDK | Asynchronous communication with LM Studio |
| Tool Protocol | Model Context Protocol (MCP) | Standardized tool server integration |
| RAG Framework | LangChain | Document processing and retrieval pipeline |
| PDF Generation | ReportLab | Professional PDF report creation |
| Async Runtime | asyncio | Non-blocking I/O and concurrent operations |
| Security Tools | Nmap, Nuclei, SQLMap, Hydra, FFUF, Masscan, Metasploit, etc. | Penetration testing tool suite (18 tools) |

---

### 6. Operating Modes

#### 6.1 Interactive Mode
A free-form conversational interface where users interact with the AI agent through natural language. The agent has access to all configured security tools and the RAG knowledge base. Users can request scans, ask about vulnerabilities, and generate reports from the session. Supports commands such as `multi` (multi-line input), `report` (generate Markdown report), and `pdf` (generate PDF report).

#### 6.2 Automated Workflow Mode
Provides four predefined penetration testing workflows, each consisting of 5-7 sequential steps:
- **Reconnaissance Workflow** -- Passive/active recon, port scanning, service enumeration, technology detection
- **Web Application Workflow** -- Web discovery, vulnerability scanning, SQL injection, authentication testing, SSL/TLS analysis
- **Network Infrastructure Workflow** -- Network mapping, service discovery, exploitation, privilege escalation
- **Full Penetration Test Workflow** -- All phases combined end-to-end

Each step is a templated prompt with target substitution, executed sequentially through the LLM with tool access.

#### 6.3 Agent Mode (Autonomous)
The most advanced mode, implementing a **Pentesting Task Tree (PTT)** methodology:
1. The user specifies a goal (e.g., "Find all vulnerabilities") and a target.
2. The LLM generates an initial task tree with 5-8 prioritized tasks.
3. An autonomous iteration loop executes:
   - **Task Selection** -- LLM selects the highest-priority pending task
   - **Execution** -- Task is executed using appropriate MCP tools
   - **Analysis** -- Results are analyzed for vulnerabilities and findings
   - **Expansion** -- New follow-up tasks are generated based on discoveries
4. The loop continues until the goal is achieved or the iteration limit is reached (default: 50, max: 200).
5. Users can pause execution at any iteration to review progress, add tasks, or stop.

---

### 7. Key Features

1. **Autonomous Reasoning** -- The AI agent independently plans, executes, and adapts penetration testing strategies using a hierarchical task tree with priority and risk classification.

2. **18 Integrated Security Tools** -- Nmap, Nuclei, SQLMap, Hydra, FFUF, Masscan, HTTPx, Katana, Amass, Arjun, Assetfinder, AlterX, ShuffleDNS, SSL Scanner, Scout Suite, Metasploit, Wayback URLs, and Certificate Transparency -- all orchestrated through the Model Context Protocol.

3. **RAG Knowledge Base** -- Embedding-based semantic search over security reference documents (pentesting methodology, OWASP vulnerabilities, CVE database, tool cheatsheets) to augment LLM responses with domain-specific knowledge.

4. **Resilient Local LLM Integration** -- Retry logic, automatic context trimming, recoverable error detection, and message size capping to handle the practical limitations of local LLM inference.

5. **Professional Reporting** -- Automated generation of Markdown and PDF reports with severity-coded vulnerability tables, executive summaries, remediation guidance, and compliance disclaimers.

6. **Privacy-Preserving** -- All processing runs locally using open-source models; no data is transmitted to external cloud services.

7. **Token-Aware Conversation Management** -- Automatic conversation history trimming to fit within the effective context window of the local LLM.

---

### 8. Data Flow

```
User Input
    |
    v
PentestAgent (Orchestrator)
    |
    +---> ConversationManager (token-aware history)
    |
    +---> AgentRunner.run_query()
            |
            +---> RAG Knowledge Base (semantic search)
            |       |
            |       v
            |     Relevant security knowledge injected into system prompt
            |
            +---> LM Studio (local LLM inference)
            |       |
            |       v
            |     LLM response (may include tool_calls)
            |
            +---> MCPManager.execute_tool()
            |       |
            |       v
            |     Tool results (scan output, findings)
            |
            +---> Tool results fed back to LLM for interpretation
                    |
                    v
                  Final response / vulnerability findings
                    |
                    v
                  ReportGenerator (Markdown + PDF)
```

---

### 9. Implementation Highlights

- **Asynchronous Architecture**: The entire application uses Python's `asyncio` with `AsyncOpenAI` for non-blocking I/O, enabling responsive tool execution and streaming LLM output.

- **Singleton Configuration Pattern**: `AppConfig` ensures a single LM Studio client instance is shared across all modules, preventing resource duplication.

- **Hybrid Vulnerability Extraction**: Agent mode uses a two-phase extraction strategy -- first attempting structured JSON parsing from LLM output, then falling back to keyword-based regex matching for robustness with smaller local models.

- **Context Budget Management**: Token budgets are carefully managed across three levels -- individual messages (6,000 chars), conversation history (24,000 tokens), and total context (32,768 tokens) -- with automatic trimming at each level.

- **Modular Tool Integration**: The MCP protocol allows adding new security tools by simply updating `mcp.json` without code changes. The interactive configuration utility auto-detects installed tools on the system.

---

### 10. Project Statistics

| Metric | Value |
|--------|-------|
| Total Lines of Code | ~4,400+ |
| Core Python Modules | 29 |
| Security Tools Supported | 18 |
| Predefined Workflows | 4 |
| Knowledge Base Documents | 6 |
| Operating Modes | 3 (Interactive, Workflow, Agent) |
| Max Agent Iterations | 200 |
| Default Context Window | 32,768 tokens |

---

### 11. Future Scope

1. **Multi-Agent Collaboration** -- Deploy multiple specialized agents (recon agent, exploitation agent, reporting agent) that collaborate on complex assessments.
2. **Web-Based Dashboard** -- Replace the CLI interface with a web UI for real-time visualization of the task tree, findings, and scan progress.
3. **Larger Model Support** -- Integrate more capable local models (e.g., 70B parameter models) for improved reasoning and reduced hallucination.
4. **Compliance Mapping** -- Automatically map discovered vulnerabilities to compliance frameworks (OWASP Top 10, NIST, PCI-DSS).
5. **Historical Analysis** -- Store and compare results across multiple engagements to track remediation progress.
6. **Cloud Infrastructure Testing** -- Expand tool integration to cover AWS, Azure, and GCP security assessments.

---

### 12. Conclusion

ROYCREW demonstrates the feasibility of using locally-hosted large language models for autonomous penetration testing. By combining an LLM with the Model Context Protocol for tool orchestration, a RAG knowledge base for domain expertise, and a hierarchical task tree methodology for autonomous reasoning, the system provides a capable and privacy-preserving security testing assistant. The project bridges the gap between AI-powered automation and practical cybersecurity operations, offering three levels of human oversight -- from fully interactive to fully autonomous -- to accommodate different testing scenarios and expertise levels.

---

### 13. References

1. OpenAI API Specification -- Used for LM Studio compatibility layer
2. Model Context Protocol (MCP) -- Anthropic's protocol for LLM-tool integration
3. OWASP Testing Guide -- Penetration testing methodology reference
4. NIST SP 800-115 -- Technical Guide to Information Security Testing and Assessment
5. LangChain Framework -- Document processing and RAG pipeline
6. Qwen 2.5 Technical Report -- Language model architecture and capabilities

---

*Prepared by: Rahul Dixit*
*Project: ROYCREW v1.0.0*
*Date: April 2025*
