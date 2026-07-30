from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

doc = Document()

style = doc.styles['Normal']
font = style.font
font.name = 'Times New Roman'
font.size = Pt(12)
style.paragraph_format.line_spacing = 1.5
style.paragraph_format.space_after = Pt(6)

for i in range(1, 4):
    heading_style = doc.styles[f'Heading {i}']
    heading_style.font.name = 'Times New Roman'
    heading_style.font.color.rgb = RGBColor(0, 0, 0)

sections = doc.sections
for section in sections:
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.54)
    section.right_margin = Cm(2.54)

# ── COVER PAGE ──

for _ in range(6):
    doc.add_paragraph()

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title.add_run('ROYCREW')
run.bold = True
run.font.size = Pt(28)
run.font.name = 'Times New Roman'

subtitle = doc.add_paragraph()
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = subtitle.add_run('AI-Powered Autonomous Penetration Testing Agent')
run.bold = True
run.font.size = Pt(16)
run.font.name = 'Times New Roman'

doc.add_paragraph()

line = doc.add_paragraph()
line.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = line.add_run('─' * 40)
run.font.size = Pt(12)

doc.add_paragraph()

synopsis_label = doc.add_paragraph()
synopsis_label.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = synopsis_label.add_run('PROJECT SYNOPSIS')
run.bold = True
run.font.size = Pt(18)
run.font.name = 'Times New Roman'

doc.add_paragraph()
doc.add_paragraph()

details = [
    ('Prepared by', 'Rahul Dixit'),
    ('Project Version', '1.0.0'),
    ('Date', 'April 2025'),
]
for label, value in details:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(f'{label}: ')
    run.bold = True
    run.font.size = Pt(12)
    run = p.add_run(value)
    run.font.size = Pt(12)

doc.add_page_break()

# ── TABLE OF CONTENTS placeholder ──

toc_heading = doc.add_heading('Table of Contents', level=1)
doc.add_paragraph()

toc_items = [
    ('1.', 'Introduction'),
    ('2.', 'Problem Statement'),
    ('3.', 'Objectives'),
    ('4.', 'System Architecture'),
    ('5.', 'Technology Stack'),
    ('6.', 'Operating Modes'),
    ('7.', 'Key Features'),
    ('8.', 'Data Flow'),
    ('9.', 'Implementation Highlights'),
    ('10.', 'Project Statistics'),
    ('11.', 'Future Scope'),
    ('12.', 'Conclusion'),
    ('13.', 'References'),
]
for num, item in toc_items:
    p = doc.add_paragraph()
    run = p.add_run(f'{num}  {item}')
    run.font.size = Pt(12)

doc.add_page_break()

# ── Helper functions ──

def add_section_heading(text):
    doc.add_heading(text, level=1)

def add_sub_heading(text):
    doc.add_heading(text, level=2)

def add_para(text, bold=False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    if bold:
        run.bold = True
    return p

def add_bullet(text, level=0):
    p = doc.add_paragraph(text, style='List Bullet')
    p.paragraph_format.left_indent = Cm(1.27 + level * 1.27)
    return p

def add_table(headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Light Grid Accent 1'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        for paragraph in hdr_cells[i].paragraphs:
            for run in paragraph.runs:
                run.bold = True
                run.font.size = Pt(11)
                run.font.name = 'Times New Roman'
    for row_data in rows:
        row_cells = table.add_row().cells
        for i, val in enumerate(row_data):
            row_cells[i].text = val
            for paragraph in row_cells[i].paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(11)
                    run.font.name = 'Times New Roman'
    doc.add_paragraph()
    return table

# ── 1. Introduction ──

add_section_heading('1. Introduction')
add_para(
    'ROYCREW is an AI-powered autonomous penetration testing agent that leverages a locally-hosted '
    'Large Language Model (LLM) to perform authorized security assessments. The system integrates a '
    'local LLM (Qwen 2.5 7B via LM Studio), the Model Context Protocol (MCP) for tool orchestration, '
    'and a Retrieval-Augmented Generation (RAG) knowledge base to automate and assist in penetration '
    'testing workflows.'
)
add_para(
    'The project demonstrates the practical application of modern AI techniques to the domain of '
    'cybersecurity, enabling both guided and fully autonomous security testing through natural language '
    'interaction. All processing runs locally using open-source models, ensuring complete data privacy '
    'and eliminating dependency on cloud-based AI services.'
)

# ── 2. Problem Statement ──

add_section_heading('2. Problem Statement')
add_para(
    'Traditional penetration testing is a highly skilled, labor-intensive process that requires deep '
    'expertise across networking, web application security, and system administration. Security '
    'professionals must manually select tools, interpret results, and chain findings together to '
    'discover vulnerabilities. This process is time-consuming, error-prone, and difficult to scale.'
)
add_para(
    'There is a need for intelligent automation that can assist security professionals by reasoning '
    'about targets, selecting appropriate tools, analyzing results, and autonomously driving the testing '
    'process while maintaining human oversight.'
)

# ── 3. Objectives ──

add_section_heading('3. Objectives')
objectives = [
    'Develop an AI agent capable of autonomously planning and executing penetration testing tasks using a hierarchical task tree methodology.',
    'Integrate industry-standard security tools (Nmap, Nuclei, SQLMap, Hydra, etc.) via the Model Context Protocol for seamless tool orchestration.',
    'Implement a RAG-based knowledge base to provide the LLM with domain-specific security expertise during testing.',
    'Support three operating modes \u2014 Interactive, Automated Workflows, and Autonomous Agent Mode \u2014 to serve varying levels of user expertise and oversight requirements.',
    'Generate professional penetration testing reports in Markdown and PDF formats with vulnerability severity classification and remediation guidance.',
    'Ensure all operations run locally using open-source models, preserving data privacy and eliminating dependency on cloud-based AI services.',
]
for obj in objectives:
    add_bullet(obj)

# ── 4. System Architecture ──

add_section_heading('4. System Architecture')

add_sub_heading('4.1 High-Level Architecture')
add_para(
    'The system follows a modular architecture with the PentestAgent as the central orchestrator. '
    'User input flows through one of three operating modes (Interactive, Workflow, or Agent Mode), '
    'all of which rely on the AgentRunner for LLM communication. The AgentRunner interfaces with '
    'three subsystems: the local LLM (via LM Studio), the MCP Manager (for tool execution), and '
    'the RAG Knowledge Base (for domain context injection).'
)

# Architecture diagram as a simple text block
arch_para = doc.add_paragraph()
arch_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
arch_text = (
    'User (CLI)\n'
    '    \u2193\n'
    'PentestAgent (Orchestrator)\n'
    '    \u2193\n'
    '\u250c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u252c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u252c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2510\n'
    'Interactive Mode   Workflow Engine   Agent Mode Controller\n'
    '\u2514\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2534\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2534\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2518\n'
    '    \u2193\n'
    'AgentRunner (LLM Interface)\n'
    '    \u2193\n'
    '\u250c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u252c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u252c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2510\n'
    'LM Studio (LLM)    MCP Manager       RAG Knowledge Base\n'
    '                   (18 Security Tools)\n'
)
run = arch_para.add_run(arch_text)
run.font.name = 'Courier New'
run.font.size = Pt(9)

doc.add_paragraph()

add_sub_heading('4.2 Module Description')
add_table(
    ['Module', 'Purpose'],
    [
        ['config/', 'Application configuration, environment variables, LM Studio client initialization (Singleton pattern), system prompts, and token budget constants'],
        ['core/', 'Core agent logic \u2014 LLM query execution with streaming, retry, and context trimming; autonomous task tree loop; hierarchical task management; prompt engineering for agent reasoning'],
        ['tools/', 'MCP server connection management (stdio/SSE transports), tool discovery, tool execution, and interactive tool configuration with auto-detection of 18 security tools'],
        ['rag/', 'Document loading, chunking (500 words, 50-word overlap), embedding generation via LM Studio, and cosine similarity-based semantic search'],
        ['ui/', 'Terminal menu system and token-aware conversation history management with automatic trimming'],
        ['workflows/', 'Four predefined penetration testing workflow templates and sequential step execution engine'],
        ['reporting/', 'Markdown and PDF report generation with professional formatting, severity color coding, vulnerability tables, and remediation recommendations'],
        ['knowledge/', 'RAG knowledge base documents covering pentesting methodology, web vulnerabilities, common CVEs, and attack vectors'],
    ]
)

# ── 5. Technology Stack ──

add_section_heading('5. Technology Stack')
add_table(
    ['Category', 'Technology', 'Purpose'],
    [
        ['Programming Language', 'Python 3.10+', 'Core application development'],
        ['LLM Inference', 'LM Studio', 'Local LLM hosting with OpenAI-compatible API'],
        ['Language Model', 'Qwen 2.5 7B Instruct (1M)', 'Natural language understanding and reasoning'],
        ['Embedding Model', 'Nomic Embed Text v1.5', 'Document vectorization for RAG'],
        ['LLM Client', 'AsyncOpenAI SDK', 'Asynchronous communication with LM Studio'],
        ['Tool Protocol', 'Model Context Protocol (MCP)', 'Standardized tool server integration'],
        ['RAG Framework', 'LangChain', 'Document processing and retrieval pipeline'],
        ['PDF Generation', 'ReportLab', 'Professional PDF report creation'],
        ['Async Runtime', 'asyncio', 'Non-blocking I/O and concurrent operations'],
        ['Security Tools', 'Nmap, Nuclei, SQLMap, Hydra, FFUF, Masscan, Metasploit, etc.', 'Penetration testing tool suite (18 tools)'],
    ]
)

# ── 6. Operating Modes ──

add_section_heading('6. Operating Modes')

add_sub_heading('6.1 Interactive Mode')
add_para(
    'A free-form conversational interface where users interact with the AI agent through natural language. '
    'The agent has access to all configured security tools and the RAG knowledge base. Users can request '
    'scans, ask about vulnerabilities, and generate reports from the session. Supports commands such as '
    'multi (multi-line input), report (generate Markdown report), and pdf (generate PDF report).'
)

add_sub_heading('6.2 Automated Workflow Mode')
add_para(
    'Provides four predefined penetration testing workflows, each consisting of 5\u20137 sequential steps:'
)
add_bullet('Reconnaissance Workflow \u2014 Passive/active recon, port scanning, service enumeration, technology detection')
add_bullet('Web Application Workflow \u2014 Web discovery, vulnerability scanning, SQL injection, authentication testing, SSL/TLS analysis')
add_bullet('Network Infrastructure Workflow \u2014 Network mapping, service discovery, exploitation, privilege escalation')
add_bullet('Full Penetration Test Workflow \u2014 All phases combined end-to-end')
add_para(
    'Each step is a templated prompt with target substitution, executed sequentially through the LLM with tool access.'
)

add_sub_heading('6.3 Agent Mode (Autonomous)')
add_para(
    'The most advanced mode, implementing a Pentesting Task Tree (PTT) methodology:'
)
add_bullet('The user specifies a goal (e.g., "Find all vulnerabilities") and a target.')
add_bullet('The LLM generates an initial task tree with 5\u20138 prioritized tasks.')
add_bullet('An autonomous iteration loop executes: Task Selection \u2192 Execution \u2192 Analysis \u2192 Expansion.')
add_bullet('The loop continues until the goal is achieved or the iteration limit is reached (default: 50, max: 200).')
add_bullet('Users can pause execution at any iteration to review progress, add tasks, or stop.')

# ── 7. Key Features ──

add_section_heading('7. Key Features')
features = [
    ('Autonomous Reasoning', 'The AI agent independently plans, executes, and adapts penetration testing strategies using a hierarchical task tree with priority and risk classification.'),
    ('18 Integrated Security Tools', 'Nmap, Nuclei, SQLMap, Hydra, FFUF, Masscan, HTTPx, Katana, Amass, Arjun, Assetfinder, AlterX, ShuffleDNS, SSL Scanner, Scout Suite, Metasploit, Wayback URLs, and Certificate Transparency \u2014 all orchestrated through the Model Context Protocol.'),
    ('RAG Knowledge Base', 'Embedding-based semantic search over security reference documents (pentesting methodology, OWASP vulnerabilities, CVE database, tool cheatsheets) to augment LLM responses with domain-specific knowledge.'),
    ('Resilient Local LLM Integration', 'Retry logic, automatic context trimming, recoverable error detection, and message size capping to handle the practical limitations of local LLM inference.'),
    ('Professional Reporting', 'Automated generation of Markdown and PDF reports with severity-coded vulnerability tables, executive summaries, remediation guidance, and compliance disclaimers.'),
    ('Privacy-Preserving', 'All processing runs locally using open-source models; no data is transmitted to external cloud services.'),
    ('Token-Aware Conversation Management', 'Automatic conversation history trimming to fit within the effective context window of the local LLM.'),
]
for title, desc in features:
    p = doc.add_paragraph()
    run = p.add_run(f'{title}: ')
    run.bold = True
    run.font.size = Pt(12)
    run = p.add_run(desc)
    run.font.size = Pt(12)

# ── 8. Data Flow ──

add_section_heading('8. Data Flow')
add_para(
    'The data flow through ROYCREW follows a layered pipeline:'
)
steps = [
    'User input is received through the CLI terminal menu system.',
    'The PentestAgent orchestrator routes the input to the appropriate operating mode (Interactive, Workflow, or Agent Mode).',
    'The ConversationManager maintains token-aware chat history with automatic trimming.',
    'The AgentRunner processes queries by: (a) searching the RAG Knowledge Base for relevant security context, (b) injecting retrieved knowledge into the system prompt, and (c) sending the enriched prompt to the local LLM via LM Studio.',
    'If the LLM responds with tool calls, the MCP Manager executes the requested security tools and feeds results back to the LLM for interpretation.',
    'In Agent Mode, the Task Tree Manager tracks task status, priority, and findings across iterations while the PTT Reasoning Module generates prompts for task selection and result analysis.',
    'Final results are compiled into professional Markdown and PDF reports by the Report Generator.',
]
for i, step in enumerate(steps, 1):
    add_bullet(f'Step {i}: {step}')

# ── 9. Implementation Highlights ──

add_section_heading('9. Implementation Highlights')

highlights = [
    ('Asynchronous Architecture', 'The entire application uses Python\'s asyncio with AsyncOpenAI for non-blocking I/O, enabling responsive tool execution and streaming LLM output.'),
    ('Singleton Configuration Pattern', 'AppConfig ensures a single LM Studio client instance is shared across all modules, preventing resource duplication.'),
    ('Hybrid Vulnerability Extraction', 'Agent mode uses a two-phase extraction strategy \u2014 first attempting structured JSON parsing from LLM output, then falling back to keyword-based regex matching for robustness with smaller local models.'),
    ('Context Budget Management', 'Token budgets are carefully managed across three levels \u2014 individual messages (6,000 chars), conversation history (24,000 tokens), and total context (32,768 tokens) \u2014 with automatic trimming at each level.'),
    ('Modular Tool Integration', 'The MCP protocol allows adding new security tools by simply updating mcp.json without code changes. The interactive configuration utility auto-detects installed tools on the system.'),
]
for title, desc in highlights:
    p = doc.add_paragraph()
    run = p.add_run(f'{title}: ')
    run.bold = True
    run = p.add_run(desc)

# ── 10. Project Statistics ──

add_section_heading('10. Project Statistics')
add_table(
    ['Metric', 'Value'],
    [
        ['Total Lines of Code', '~4,400+'],
        ['Core Python Modules', '29'],
        ['Security Tools Supported', '18'],
        ['Predefined Workflows', '4'],
        ['Knowledge Base Documents', '6'],
        ['Operating Modes', '3 (Interactive, Workflow, Agent)'],
        ['Max Agent Iterations', '200'],
        ['Default Context Window', '32,768 tokens'],
    ]
)

# ── 11. Future Scope ──

add_section_heading('11. Future Scope')
future = [
    ('Multi-Agent Collaboration', 'Deploy multiple specialized agents (recon agent, exploitation agent, reporting agent) that collaborate on complex assessments.'),
    ('Web-Based Dashboard', 'Replace the CLI interface with a web UI for real-time visualization of the task tree, findings, and scan progress.'),
    ('Larger Model Support', 'Integrate more capable local models (e.g., 70B parameter models) for improved reasoning and reduced hallucination.'),
    ('Compliance Mapping', 'Automatically map discovered vulnerabilities to compliance frameworks (OWASP Top 10, NIST, PCI-DSS).'),
    ('Historical Analysis', 'Store and compare results across multiple engagements to track remediation progress.'),
    ('Cloud Infrastructure Testing', 'Expand tool integration to cover AWS, Azure, and GCP security assessments.'),
]
for title, desc in future:
    add_bullet(f'{title} \u2014 {desc}')

# ── 12. Conclusion ──

add_section_heading('12. Conclusion')
add_para(
    'ROYCREW demonstrates the feasibility of using locally-hosted large language models for autonomous '
    'penetration testing. By combining an LLM with the Model Context Protocol for tool orchestration, '
    'a RAG knowledge base for domain expertise, and a hierarchical task tree methodology for autonomous '
    'reasoning, the system provides a capable and privacy-preserving security testing assistant.'
)
add_para(
    'The project bridges the gap between AI-powered automation and practical cybersecurity operations, '
    'offering three levels of human oversight \u2014 from fully interactive to fully autonomous \u2014 to '
    'accommodate different testing scenarios and expertise levels.'
)

# ── 13. References ──

add_section_heading('13. References')
refs = [
    'OpenAI API Specification \u2014 Used for LM Studio compatibility layer',
    'Model Context Protocol (MCP) \u2014 Anthropic\'s protocol for LLM-tool integration',
    'OWASP Testing Guide \u2014 Penetration testing methodology reference',
    'NIST SP 800-115 \u2014 Technical Guide to Information Security Testing and Assessment',
    'LangChain Framework \u2014 Document processing and RAG pipeline',
    'Qwen 2.5 Technical Report \u2014 Language model architecture and capabilities',
]
for i, ref in enumerate(refs, 1):
    add_bullet(f'[{i}] {ref}')

# ── Save ──

output_path = '/Users/WIN11/Desktop/roycrew/ROYCREW_Synopsis.docx'
doc.save(output_path)
print(f'Synopsis saved to: {output_path}')
