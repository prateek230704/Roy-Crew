"""Terminal menu system for ROYCREW."""

from colorama import Fore, Style

from config.constants import MENU_TITLE, MENU_OPTIONS
from workflows.workflow_definitions import WORKFLOWS


class MenuSystem:
    """Handles terminal-based menu display and input."""

    def show_main_menu(self) -> str:
        """Display the main menu and return user choice."""
        print(f"\n{Fore.CYAN}{'='*40}")
        print(f"  {MENU_TITLE}")
        print(f"{'='*40}{Style.RESET_ALL}\n")

        for key, label in MENU_OPTIONS.items():
            print(f"  {Fore.GREEN}{key}{Style.RESET_ALL}. {label}")

        choice = input(
            f"\n{Fore.GREEN}Select option: {Style.RESET_ALL}"
        ).strip()
        return choice

    def show_workflow_menu(self) -> str | None:
        """Display workflow selection menu."""
        print(f"\n{Fore.YELLOW}Available Workflows:{Style.RESET_ALL}\n")

        workflow_list = list(WORKFLOWS.items())
        for i, (key, workflow) in enumerate(workflow_list, 1):
            print(
                f"  {Fore.GREEN}{i}{Style.RESET_ALL}. "
                f"{workflow['name']} - {workflow['description']}"
            )
        print(f"  {Fore.GREEN}0{Style.RESET_ALL}. Back to main menu")

        choice = input(
            f"\n{Fore.GREEN}Select workflow: {Style.RESET_ALL}"
        ).strip()

        try:
            idx = int(choice)
            if idx == 0:
                return None
            if 1 <= idx <= len(workflow_list):
                return workflow_list[idx - 1][0]
        except ValueError:
            pass

        print(f"{Fore.RED}Invalid choice.{Style.RESET_ALL}")
        return None

    def confirm(self, message: str) -> bool:
        """Ask for user confirmation."""
        response = input(
            f"{Fore.YELLOW}{message} (y/n): {Style.RESET_ALL}"
        ).strip().lower()
        return response in ("y", "yes")
