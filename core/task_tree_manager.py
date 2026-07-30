"""Pentesting Task Tree (PTT) manager for hierarchical task tracking."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class TaskStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    VULNERABLE = "vulnerable"
    SKIPPED = "skipped"


class TaskPriority(Enum):
    CRITICAL = 1
    HIGH = 2
    MEDIUM = 3
    LOW = 4
    INFORMATIONAL = 5


class RiskLevel(Enum):
    SAFE = "safe"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class TaskNode:
    """A single node in the Pentesting Task Tree."""

    id: str
    name: str
    description: str
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM
    risk_level: RiskLevel = RiskLevel.LOW
    parent_id: Optional[str] = None
    children: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    result: Optional[str] = None
    tool_used: Optional[str] = None
    findings: list[str] = field(default_factory=list)
    vulnerabilities: list[dict] = field(default_factory=list)
    iteration_created: int = 0
    iteration_completed: Optional[int] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "status": self.status.value,
            "priority": self.priority.value,
            "risk_level": self.risk_level.value,
            "parent_id": self.parent_id,
            "children": self.children,
            "dependencies": self.dependencies,
            "result": self.result,
            "tool_used": self.tool_used,
            "findings": self.findings,
            "vulnerabilities": self.vulnerabilities,
            "iteration_created": self.iteration_created,
            "iteration_completed": self.iteration_completed,
        }

    @classmethod
    def from_dict(cls, data: dict) -> TaskNode:
        return cls(
            id=data["id"],
            name=data["name"],
            description=data["description"],
            status=TaskStatus(data.get("status", "pending")),
            priority=TaskPriority(data.get("priority", 3)),
            risk_level=RiskLevel(data.get("risk_level", "low")),
            parent_id=data.get("parent_id"),
            children=data.get("children", []),
            dependencies=data.get("dependencies", []),
            result=data.get("result"),
            tool_used=data.get("tool_used"),
            findings=data.get("findings", []),
            vulnerabilities=data.get("vulnerabilities", []),
            iteration_created=data.get("iteration_created", 0),
            iteration_completed=data.get("iteration_completed"),
        )


class TaskTreeManager:
    """Manages the Pentesting Task Tree (PTT)."""

    def __init__(self):
        self.tasks: dict[str, TaskNode] = {}
        self.root_tasks: list[str] = []
        self._next_id = 1

    def _generate_id(self) -> str:
        task_id = f"PTT-{self._next_id:04d}"
        self._next_id += 1
        return task_id

    def add_task(
        self,
        name: str,
        description: str,
        priority: TaskPriority = TaskPriority.MEDIUM,
        risk_level: RiskLevel = RiskLevel.LOW,
        parent_id: Optional[str] = None,
        dependencies: Optional[list[str]] = None,
        iteration: int = 0,
    ) -> TaskNode:
        """Add a new task to the tree."""
        task_id = self._generate_id()
        task = TaskNode(
            id=task_id,
            name=name,
            description=description,
            priority=priority,
            risk_level=risk_level,
            parent_id=parent_id,
            dependencies=dependencies or [],
            iteration_created=iteration,
        )
        self.tasks[task_id] = task

        if parent_id and parent_id in self.tasks:
            self.tasks[parent_id].children.append(task_id)
        elif not parent_id:
            self.root_tasks.append(task_id)

        return task

    def update_task_status(
        self,
        task_id: str,
        status: TaskStatus,
        result: Optional[str] = None,
        tool_used: Optional[str] = None,
        findings: Optional[list[str]] = None,
        vulnerabilities: Optional[list[dict]] = None,
        iteration: Optional[int] = None,
    ) -> bool:
        """Update the status of a task."""
        if task_id not in self.tasks:
            return False

        task = self.tasks[task_id]
        task.status = status
        if result:
            task.result = result
        if tool_used:
            task.tool_used = tool_used
        if findings:
            task.findings.extend(findings)
        if vulnerabilities:
            task.vulnerabilities.extend(vulnerabilities)
            # Auto-escalate status to VULNERABLE if vulns are found
            if status == TaskStatus.COMPLETED and vulnerabilities:
                task.status = TaskStatus.VULNERABLE
        if iteration is not None and status in (
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
            TaskStatus.VULNERABLE,
        ):
            task.iteration_completed = iteration

        return True

    def get_next_task(self, current_iteration: int = 0) -> Optional[TaskNode]:
        """Get the next task to execute based on priority and dependencies."""
        pending = []
        for task in self.tasks.values():
            if task.status != TaskStatus.PENDING:
                continue
            # Check dependencies are resolved
            deps_resolved = all(
                self.tasks.get(dep_id) and self.tasks[dep_id].status
                in (TaskStatus.COMPLETED, TaskStatus.VULNERABLE, TaskStatus.SKIPPED)
                for dep_id in task.dependencies
            )
            if not deps_resolved:
                continue

            # Apply risk penalty for early iterations
            risk_penalty = 0
            if current_iteration < 10 and task.risk_level in (
                RiskLevel.HIGH,
                RiskLevel.CRITICAL,
            ):
                risk_penalty = 2

            pending.append((task, task.priority.value + risk_penalty))

        if not pending:
            return None

        pending.sort(key=lambda x: x[1])
        return pending[0][0]

    def get_all_findings(self) -> list[dict]:
        """Get all findings from completed tasks."""
        findings = []
        for task in self.tasks.values():
            if task.findings or task.vulnerabilities:
                findings.append(
                    {
                        "task_id": task.id,
                        "task_name": task.name,
                        "findings": task.findings,
                        "vulnerabilities": task.vulnerabilities,
                        "tool_used": task.tool_used,
                        "status": task.status.value,
                    }
                )
        return findings

    def get_all_vulnerabilities(self) -> list[dict]:
        """Get all structured vulnerabilities across all tasks."""
        all_vulns = []
        for task in self.tasks.values():
            for vuln in task.vulnerabilities:
                vuln_entry = dict(vuln)
                vuln_entry["task_id"] = task.id
                vuln_entry["task_name"] = task.name
                vuln_entry["tool_used"] = task.tool_used
                all_vulns.append(vuln_entry)
        return all_vulns

    def get_tree_summary(self) -> str:
        """Get a text summary of the task tree state."""
        lines = ["=== Pentesting Task Tree (PTT) Summary ===\n"]
        status_counts = {}
        for task in self.tasks.values():
            status_counts[task.status.value] = (
                status_counts.get(task.status.value, 0) + 1
            )

        lines.append(f"Total tasks: {len(self.tasks)}")
        for status, count in sorted(status_counts.items()):
            lines.append(f"  {status}: {count}")
        lines.append("")

        for task_id in self.root_tasks:
            self._format_task_tree(task_id, lines, indent=0)

        return "\n".join(lines)

    def _format_task_tree(self, task_id: str, lines: list, indent: int = 0):
        """Recursively format the task tree."""
        task = self.tasks.get(task_id)
        if not task:
            return

        prefix = "  " * indent
        status_icon = {
            TaskStatus.PENDING: "○",
            TaskStatus.IN_PROGRESS: "◉",
            TaskStatus.COMPLETED: "✓",
            TaskStatus.FAILED: "✗",
            TaskStatus.VULNERABLE: "⚠",
            TaskStatus.SKIPPED: "⊘",
        }.get(task.status, "?")

        lines.append(
            f"{prefix}{status_icon} [{task.id}] {task.name} "
            f"(P:{task.priority.name}, R:{task.risk_level.value})"
        )

        if task.findings:
            for finding in task.findings:
                lines.append(f"{prefix}  └─ Finding: {finding}")

        for child_id in task.children:
            self._format_task_tree(child_id, lines, indent + 1)

    def to_json(self) -> str:
        """Serialize the tree to JSON."""
        data = {
            "tasks": {tid: t.to_dict() for tid, t in self.tasks.items()},
            "root_tasks": self.root_tasks,
            "next_id": self._next_id,
        }
        return json.dumps(data, indent=2)

    def from_json(self, json_str: str):
        """Deserialize the tree from JSON."""
        data = json.loads(json_str)
        self.tasks = {
            tid: TaskNode.from_dict(tdata) for tid, tdata in data["tasks"].items()
        }
        self.root_tasks = data["root_tasks"]
        self._next_id = data["next_id"]
