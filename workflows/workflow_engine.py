"""Sequential workflow execution engine for ROYCREW."""

from colorama import Fore, Style

from .workflow_definitions import WORKFLOWS


class WorkflowEngine:
    """Executes predefined penetration testing workflows step by step."""

    def __init__(self, agent_runner):
        self.agent_runner = agent_runner

    async def execute(
        self, workflow_key: str, target: str, conversation_manager
    ) -> dict:
        """Execute a workflow against a target."""
        if workflow_key not in WORKFLOWS:
            return {"error": f"Unknown workflow: {workflow_key}"}

        workflow = WORKFLOWS[workflow_key]
        workflow_name = workflow["name"]
        steps = workflow["steps"]

        print(f"\n{Fore.CYAN}{'='*50}")
        print(f"  Executing Workflow: {workflow_name}")
        print(f"  Target: {target}")
        print(f"  Steps: {len(steps)}")
        print(f"{'='*50}{Style.RESET_ALL}\n")

        results = {
            "workflow_name": workflow_name,
            "target": target,
            "steps": [],
            "vulnerabilities": [],
        }

        for i, step in enumerate(steps, 1):
            step_name = step["name"]
            prompt = step["prompt"].replace("{target}", target)

            print(
                f"\n{Fore.YELLOW}[Step {i}/{len(steps)}] "
                f"{step_name}{Style.RESET_ALL}"
            )
            print(f"{Fore.CYAN}{'─'*40}{Style.RESET_ALL}")

            # Add step prompt to conversation for context continuity
            conversation_manager.add_message("user", prompt)
            messages = conversation_manager.get_messages()

            # Execute the step
            print(f"{Fore.GREEN}", end="")
            response = await self.agent_runner.run_query(messages)
            print(Style.RESET_ALL, end="")

            if response:
                conversation_manager.add_message("assistant", response)

            results["steps"].append(
                {
                    "name": step_name,
                    "prompt": prompt,
                    "result": response or "No output",
                }
            )

            print(
                f"\n{Fore.GREEN}[✓] Step {i} complete.{Style.RESET_ALL}"
            )

        print(f"\n{Fore.CYAN}{'='*50}")
        print(f"  Workflow Complete: {workflow_name}")
        print(f"{'='*50}{Style.RESET_ALL}")

        return results
