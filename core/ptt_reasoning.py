"""PTT Reasoning Module — generates compact prompts for task tree operations.

Prompts are kept short to fit within LM Studio's effective context window
for qwen2.5-7b (~8K tokens).
"""

from .task_tree_manager import TaskTreeManager, TaskNode


class PTTReasoningModule:
    """Generates reasoning prompts for the Pentesting Task Tree."""

    @staticmethod
    def generate_task_selection_prompt(
        tree_manager: TaskTreeManager,
        goal: str,
        target: str,
        current_iteration: int,
        max_iterations: int,
    ) -> str:
        """Generate a compact prompt for the LLM to select the next task."""
        # Only include a brief status, not the full tree dump
        pending = []
        completed = []
        for task in tree_manager.tasks.values():
            if task.status.value == "pending":
                pending.append(f"  {task.id}: {task.name}")
            elif task.status.value in ("completed", "vulnerable"):
                short = f"  {task.id}: {task.name} [{task.status.value}]"
                if task.findings:
                    short += f" -> {task.findings[0][:80]}"
                completed.append(short)

        pending_text = "\n".join(pending[:10]) if pending else "  (none)"
        completed_text = "\n".join(completed[-5:]) if completed else "  (none)"

        return f"""Goal: {goal} | Target: {target} | Iteration: {current_iteration}/{max_iterations}

Pending tasks:
{pending_text}

Recent completed:
{completed_text}

Select next task or add new ones. Reply with JSON:
{{"selected_task_id": "PTT-XXXX", "reasoning": "why", "new_tasks": [{{"name": "x", "description": "y", "priority": "high", "risk_level": "low"}}], "tool_to_use": "toolname", "tool_arguments": {{}}}}"""

    @staticmethod
    def generate_result_analysis_prompt(
        task: TaskNode, tool_output: str, target: str
    ) -> str:
        """Generate a compact prompt to analyze tool execution results."""
        # Truncate tool output to avoid blowing context
        output = tool_output[:3000] if tool_output else "No output"

        return f"""Analyze this pentest output for {target}.
Task: {task.name}

Output:
{output}

RULES: If ANY vulnerability found (SQLi, XSS, LFI, SSRF, weak creds, info disclosure, etc.) set status="vulnerable". List each vuln.

Reply JSON:
{{"status": "vulnerable|completed|failed", "findings": ["finding1"], "vulnerabilities": [{{"title": "name", "severity": "Critical|High|Medium|Low", "description": "what", "evidence": "proof", "remediation": "fix"}}], "suggested_follow_up_tasks": [{{"name": "x", "description": "y", "priority": "high", "risk_level": "low"}}]}}"""

    @staticmethod
    def generate_initial_tasks_prompt(goal: str, target: str) -> str:
        """Generate a compact prompt to create the initial task tree."""
        return f"""Create a pentest task tree for:
Goal: {goal}
Target: {target}

Reply with a JSON array of 5-8 tasks covering: recon, scanning, vuln assessment, exploitation, reporting.

[{{"name": "Port Scan", "description": "Scan {target} for open ports", "priority": "high", "risk_level": "safe", "phase": "recon", "dependencies": []}}]

Keep tasks specific to {target}. Start with safe recon, then scanning, then vuln testing."""
