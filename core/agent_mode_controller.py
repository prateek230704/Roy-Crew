"""Autonomous agent mode controller using PTT-based reasoning."""

import json
from typing import Optional

from colorama import Fore, Style

from config.constants import DEFAULT_MAX_ITERATIONS, MAX_ITERATIONS_LIMIT
from .agent_runner import AgentRunner
from .task_tree_manager import (
    TaskTreeManager,
    TaskStatus,
    TaskPriority,
    RiskLevel,
)
from .ptt_reasoning import PTTReasoningModule

# Keep conversation history manageable for local LLMs
MAX_HISTORY_MESSAGES = 20
CONSECUTIVE_FAIL_LIMIT = 3


class AgentModeController:
    """Controls autonomous penetration testing agent execution."""

    def __init__(self, agent_runner: AgentRunner, mcp_manager=None):
        self.agent_runner = agent_runner
        self.mcp_manager = mcp_manager
        self.tree_manager = TaskTreeManager()
        self.reasoning = PTTReasoningModule()
        self.is_paused = False
        self.should_stop = False

    async def run(
        self,
        goal: str,
        target: str,
        max_iterations: int = DEFAULT_MAX_ITERATIONS,
        conversation_history: Optional[list[dict]] = None,
    ) -> dict:
        """Run the autonomous agent loop."""
        max_iterations = min(max_iterations, MAX_ITERATIONS_LIMIT)
        history = conversation_history or []

        print(f"\n{Fore.CYAN}{'='*60}")
        print(f"  ROYCREW Agent Mode - Autonomous Penetration Testing")
        print(f"{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}Goal: {goal}")
        print(f"Target: {target}")
        print(f"Max Iterations: {max_iterations}{Style.RESET_ALL}\n")

        # Phase 1: Generate initial task tree
        print(f"{Fore.CYAN}[*] Generating initial task tree...{Style.RESET_ALL}")
        await self._initialize_task_tree(goal, target, history)

        # Phase 2: Iterative execution
        iteration = 0
        consecutive_failures = 0

        while iteration < max_iterations and not self.should_stop:
            if self.is_paused:
                action = input(
                    f"\n{Fore.YELLOW}[PAUSED] Enter command "
                    f"(resume/stop/status/add): {Style.RESET_ALL}"
                ).strip().lower()
                if action == "resume":
                    self.is_paused = False
                elif action == "stop":
                    self.should_stop = True
                    break
                elif action == "status":
                    print(self.tree_manager.get_tree_summary())
                elif action == "add":
                    task_name = input("Task name: ").strip()
                    task_desc = input("Description: ").strip()
                    if task_name and task_desc:
                        self.tree_manager.add_task(
                            task_name, task_desc, iteration=iteration
                        )
                        print(f"{Fore.GREEN}Task added.{Style.RESET_ALL}")
                continue

            iteration += 1
            print(
                f"\n{Fore.CYAN}{'─'*40}\n"
                f"  Iteration {iteration}/{max_iterations}\n"
                f"{'─'*40}{Style.RESET_ALL}"
            )

            # Trim history to prevent context overflow on local LLMs
            self._trim_history(history)

            try:
                # Get next task
                next_task = self.tree_manager.get_next_task(iteration)
                if not next_task:
                    # Ask LLM if there are more tasks to add
                    selection_prompt = self.reasoning.generate_task_selection_prompt(
                        self.tree_manager, goal, target, iteration, max_iterations
                    )
                    history.append({"role": "user", "content": selection_prompt})
                    response = await self.agent_runner.run_query(
                        history, stream=False
                    )
                    history.append({"role": "assistant", "content": response})

                    # Check for error responses
                    if response.startswith("[ERROR]"):
                        consecutive_failures += 1
                        if consecutive_failures >= CONSECUTIVE_FAIL_LIMIT:
                            print(
                                f"\n{Fore.RED}[!] {CONSECUTIVE_FAIL_LIMIT} consecutive "
                                f"failures. Stopping agent.{Style.RESET_ALL}"
                            )
                            break
                        continue

                    new_tasks = self._parse_new_tasks(response)
                    if not new_tasks:
                        print(
                            f"\n{Fore.GREEN}[✓] All tasks completed. "
                            f"No more tasks to execute.{Style.RESET_ALL}"
                        )
                        break
                    for task_data in new_tasks:
                        self._add_task_from_dict(task_data, iteration)
                    consecutive_failures = 0
                    continue

                # Execute the task
                print(
                    f"{Fore.YELLOW}[>] Executing: {next_task.name} "
                    f"(ID: {next_task.id}){Style.RESET_ALL}"
                )
                self.tree_manager.update_task_status(
                    next_task.id, TaskStatus.IN_PROGRESS
                )

                # Build execution prompt
                selection_prompt = self.reasoning.generate_task_selection_prompt(
                    self.tree_manager, goal, target, iteration, max_iterations
                )
                history.append({"role": "user", "content": selection_prompt})

                response = await self.agent_runner.run_query(history)
                history.append({"role": "assistant", "content": response})

                # Check for error responses from LLM
                if response.startswith("[ERROR]"):
                    print(
                        f"{Fore.YELLOW}[!] LLM error during task execution. "
                        f"Marking task as failed.{Style.RESET_ALL}"
                    )
                    self.tree_manager.update_task_status(
                        next_task.id, TaskStatus.FAILED, iteration=iteration
                    )
                    consecutive_failures += 1
                    if consecutive_failures >= CONSECUTIVE_FAIL_LIMIT:
                        print(
                            f"\n{Fore.RED}[!] {CONSECUTIVE_FAIL_LIMIT} consecutive "
                            f"failures. Stopping agent.{Style.RESET_ALL}"
                        )
                        break
                    continue

                # Analyze results
                analysis_prompt = self.reasoning.generate_result_analysis_prompt(
                    next_task, response, target
                )
                history.append({"role": "user", "content": analysis_prompt})
                analysis = await self.agent_runner.run_query(history, stream=False)
                history.append({"role": "assistant", "content": analysis})

                # Update task based on analysis
                self._process_analysis(next_task.id, analysis, iteration)
                consecutive_failures = 0  # reset on success

            except KeyboardInterrupt:
                print(
                    f"\n{Fore.YELLOW}[!] Interrupted. Pausing agent..."
                    f"{Style.RESET_ALL}"
                )
                self.is_paused = True
            except Exception as e:
                consecutive_failures += 1
                print(
                    f"\n{Fore.RED}[ERROR] Iteration {iteration} failed: {e}"
                    f"{Style.RESET_ALL}"
                )
                # Mark current task as failed if there was one
                if next_task and next_task.status == TaskStatus.IN_PROGRESS:
                    self.tree_manager.update_task_status(
                        next_task.id, TaskStatus.FAILED, iteration=iteration
                    )
                if consecutive_failures >= CONSECUTIVE_FAIL_LIMIT:
                    print(
                        f"\n{Fore.RED}[!] {CONSECUTIVE_FAIL_LIMIT} consecutive "
                        f"failures. Stopping to preserve results.{Style.RESET_ALL}"
                    )
                    break

        # Generate summary
        summary = {
            "goal": goal,
            "target": target,
            "iterations_completed": iteration,
            "tree_summary": self.tree_manager.get_tree_summary(),
            "findings": self.tree_manager.get_all_findings(),
            "vulnerabilities": self.tree_manager.get_all_vulnerabilities(),
            "tree_json": self.tree_manager.to_json(),
        }

        print(f"\n{Fore.CYAN}{'='*60}")
        print(f"  Agent Mode Complete")
        print(f"{'='*60}{Style.RESET_ALL}")
        print(self.tree_manager.get_tree_summary())

        return summary

    @staticmethod
    def _trim_history(history: list[dict]):
        """Keep history under MAX_HISTORY_MESSAGES to avoid context overflow.

        LM Studio with qwen2.5-7b can choke on very long conversations.
        We keep the first 2 messages (initial context) + the last N messages.
        """
        if len(history) <= MAX_HISTORY_MESSAGES:
            return
        # Keep first 2 (goal setup) + last (MAX - 2) messages
        keep_tail = MAX_HISTORY_MESSAGES - 2
        trimmed = history[:2] + history[-keep_tail:]
        history.clear()
        history.extend(trimmed)

    async def _initialize_task_tree(
        self, goal: str, target: str, history: list[dict]
    ):
        """Generate initial tasks using LLM."""
        prompt = self.reasoning.generate_initial_tasks_prompt(goal, target)
        history.append({"role": "user", "content": prompt})
        response = await self.agent_runner.run_query(history, stream=False)
        history.append({"role": "assistant", "content": response})

        try:
            # Extract JSON from response
            json_start = response.find("[")
            json_end = response.rfind("]") + 1
            if json_start != -1 and json_end > json_start:
                tasks_data = json.loads(response[json_start:json_end])
                prev_id = None
                for task_data in tasks_data:
                    deps = task_data.get("dependencies", [])
                    if prev_id and not deps:
                        # Auto-chain tasks in sequence
                        pass
                    self._add_task_from_dict(task_data, iteration=0)
                print(
                    f"{Fore.GREEN}[✓] Created {len(tasks_data)} initial tasks"
                    f"{Style.RESET_ALL}"
                )
        except (json.JSONDecodeError, KeyError) as e:
            print(
                f"{Fore.RED}[!] Error parsing initial tasks: {e}"
                f"{Style.RESET_ALL}"
            )
            # Create default recon tasks
            self.tree_manager.add_task(
                "Port Scan",
                f"Perform port scan on {target}",
                priority=TaskPriority.HIGH,
                risk_level=RiskLevel.SAFE,
            )
            self.tree_manager.add_task(
                "Service Enumeration",
                f"Enumerate services on {target}",
                priority=TaskPriority.HIGH,
                risk_level=RiskLevel.LOW,
            )

    def _add_task_from_dict(self, task_data: dict, iteration: int) -> Optional[str]:
        """Add a task from a dictionary representation."""
        priority_map = {
            "critical": TaskPriority.CRITICAL,
            "high": TaskPriority.HIGH,
            "medium": TaskPriority.MEDIUM,
            "low": TaskPriority.LOW,
            "informational": TaskPriority.INFORMATIONAL,
        }
        risk_map = {
            "safe": RiskLevel.SAFE,
            "low": RiskLevel.LOW,
            "medium": RiskLevel.MEDIUM,
            "high": RiskLevel.HIGH,
            "critical": RiskLevel.CRITICAL,
        }

        task = self.tree_manager.add_task(
            name=task_data.get("name", "Unnamed Task"),
            description=task_data.get("description", ""),
            priority=priority_map.get(
                task_data.get("priority", "medium"), TaskPriority.MEDIUM
            ),
            risk_level=risk_map.get(
                task_data.get("risk_level", "low"), RiskLevel.LOW
            ),
            parent_id=task_data.get("parent_id"),
            dependencies=task_data.get("dependencies", []),
            iteration=iteration,
        )
        return task.id

    def _parse_new_tasks(self, response: str) -> list[dict]:
        """Parse new tasks from LLM response."""
        try:
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start != -1 and json_end > json_start:
                data = json.loads(response[json_start:json_end])
                return data.get("new_tasks", [])
        except (json.JSONDecodeError, KeyError):
            pass
        return []

    def _process_analysis(self, task_id: str, analysis: str, iteration: int):
        """Process LLM analysis of tool results.

        Tries JSON parsing first, then falls back to keyword-based
        vulnerability extraction for when the local LLM doesn't produce
        clean JSON.
        """
        parsed_ok = False

        try:
            json_str = self._extract_json_object(analysis)
            if json_str:
                data = json.loads(json_str)

                status_map = {
                    "completed": TaskStatus.COMPLETED,
                    "failed": TaskStatus.FAILED,
                    "vulnerable": TaskStatus.VULNERABLE,
                }
                status = status_map.get(
                    data.get("status", "completed"), TaskStatus.COMPLETED
                )

                vulnerabilities = data.get("vulnerabilities", [])

                self.tree_manager.update_task_status(
                    task_id,
                    status=status,
                    findings=data.get("findings", []),
                    vulnerabilities=vulnerabilities,
                    iteration=iteration,
                )

                # Add follow-up tasks
                for follow_up in data.get("suggested_follow_up_tasks", []):
                    self._add_task_from_dict(follow_up, iteration)

                parsed_ok = True
        except (json.JSONDecodeError, KeyError, ValueError):
            pass

        if not parsed_ok:
            # Fallback: extract vulnerabilities from plain text using keywords
            vulns, findings = self._extract_vulns_from_text(analysis)

            status = (
                TaskStatus.VULNERABLE if vulns else TaskStatus.COMPLETED
            )
            self.tree_manager.update_task_status(
                task_id,
                status=status,
                findings=findings,
                vulnerabilities=vulns,
                iteration=iteration,
            )

    def _extract_json_object(self, text: str) -> str | None:
        """Extract the outermost JSON object from text, handling nested braces."""
        start = text.find("{")
        if start == -1:
            return None
        depth = 0
        in_string = False
        escape = False
        for i in range(start, len(text)):
            c = text[i]
            if escape:
                escape = False
                continue
            if c == "\\":
                escape = True
                continue
            if c == '"' and not escape:
                in_string = not in_string
                continue
            if in_string:
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return text[start : i + 1]
        return None

    @staticmethod
    def _extract_vulns_from_text(text: str) -> tuple[list[dict], list[str]]:
        """Fallback: detect vulnerabilities from LLM plain-text output using keywords."""
        vuln_keywords = {
            "sql injection": ("SQL Injection", "Critical"),
            "sqli": ("SQL Injection", "Critical"),
            "xss": ("Cross-Site Scripting (XSS)", "High"),
            "cross-site scripting": ("Cross-Site Scripting (XSS)", "High"),
            "file inclusion": ("File Inclusion (LFI/RFI)", "High"),
            "lfi": ("Local File Inclusion", "High"),
            "rfi": ("Remote File Inclusion", "Critical"),
            "ssrf": ("Server-Side Request Forgery (SSRF)", "High"),
            "server-side request forgery": ("Server-Side Request Forgery (SSRF)", "High"),
            "crlf": ("CRLF Injection", "Medium"),
            "directory traversal": ("Directory Traversal", "High"),
            "path traversal": ("Path Traversal", "High"),
            "open redirect": ("Open Redirect", "Medium"),
            "weak password": ("Weak Credentials", "High"),
            "default credentials": ("Default Credentials", "High"),
            "default password": ("Default Credentials", "High"),
            "information disclosure": ("Information Disclosure", "Medium"),
            "sensitive file": ("Sensitive File Exposure", "Medium"),
            "directory listing": ("Directory Listing Enabled", "Low"),
            "directory index": ("Directory Listing Enabled", "Low"),
            "phpinfo": ("PHP Info Exposure", "Medium"),
            "admin panel": ("Admin Panel Exposed", "Medium"),
            "command injection": ("Command Injection", "Critical"),
            "remote code execution": ("Remote Code Execution", "Critical"),
            "rce": ("Remote Code Execution", "Critical"),
            "xxe": ("XML External Entity (XXE)", "High"),
            "csrf": ("Cross-Site Request Forgery (CSRF)", "Medium"),
            "insecure cookie": ("Insecure Cookie Configuration", "Low"),
            "missing header": ("Missing Security Header", "Low"),
        }

        text_lower = text.lower()
        found_vulns = []
        seen_titles = set()
        findings = []

        for keyword, (title, severity) in vuln_keywords.items():
            if keyword in text_lower and title not in seen_titles:
                seen_titles.add(title)

                # Try to extract evidence: find the line containing the keyword
                evidence_lines = []
                for line in text.split("\n"):
                    if keyword in line.lower():
                        evidence_lines.append(line.strip())

                evidence = "; ".join(evidence_lines[:3]) if evidence_lines else "Detected in output"

                found_vulns.append({
                    "title": title,
                    "severity": severity,
                    "description": f"{title} detected in target",
                    "evidence": evidence,
                    "remediation": f"Investigate and remediate {title}",
                })
                findings.append(f"{severity}: {title}")

        # Also pick up any generic findings from the text
        for line in text.split("\n"):
            stripped = line.strip()
            if stripped.startswith("- ") and len(stripped) > 5:
                findings.append(stripped[2:])

        return found_vulns, findings
