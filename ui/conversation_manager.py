"""Token-aware conversation history manager for ROYCREW."""

from typing import Optional

from config.constants import CONVERSATION_TOKEN_LIMIT, TOKEN_TRIM_TARGET


class ConversationManager:
    """Manages conversation history with token-aware trimming."""

    def __init__(self, model_manager):
        self.model_manager = model_manager
        self.messages: list[dict] = []

    def add_message(self, role: str, content: str):
        """Add a message and trim if over token limit."""
        self.messages.append({"role": role, "content": content})
        self._trim_if_needed()

    def get_messages(self) -> list[dict]:
        """Get the current conversation history."""
        return list(self.messages)

    def clear(self):
        """Clear all conversation history."""
        self.messages.clear()

    def get_token_count(self) -> int:
        """Get the total token count of the conversation."""
        return self.model_manager.count_messages_tokens(self.messages)

    def _trim_if_needed(self):
        """Trim oldest messages if conversation exceeds token limit."""
        current_tokens = self.get_token_count()
        if current_tokens <= CONVERSATION_TOKEN_LIMIT:
            return

        # Keep system-level context and trim from the beginning
        while (
            len(self.messages) > 2
            and self.get_token_count() > TOKEN_TRIM_TARGET
        ):
            # Remove the oldest non-system message
            self.messages.pop(0)

    def get_last_n_messages(self, n: int) -> list[dict]:
        """Get the last N messages."""
        return self.messages[-n:] if n < len(self.messages) else list(self.messages)

    def inject_context(self, context: str):
        """Inject context as a system-style message."""
        self.messages.insert(
            0, {"role": "user", "content": f"[Context]: {context}"}
        )
