"""Model provider management and token counting for ROYCREW.

Uses a word-based heuristic (~0.75 tokens per word) for token estimation
with local LM Studio models. No Rust compiler / tiktoken dependency needed.
"""

from config.app_config import AppConfig

# Average ratio: ~1.33 tokens per word for English text (≈ 4 chars per token).
# We use chars / 4 as a simple, reasonable approximation.
_CHARS_PER_TOKEN = 4


class ModelManager:
    """Manages model selection and token counting."""

    def __init__(self):
        self.config = AppConfig()
        self.model_name = self.config.get_model()

    def count_tokens(self, text: str) -> int:
        """Estimate the number of tokens in a text string."""
        return max(1, len(text) // _CHARS_PER_TOKEN)

    def count_messages_tokens(self, messages: list[dict]) -> int:
        """Estimate tokens in a list of chat messages."""
        total = 0
        for message in messages:
            total += 4  # message overhead
            for key, value in message.items():
                if isinstance(value, str):
                    total += self.count_tokens(value)
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, dict) and "text" in item:
                            total += self.count_tokens(item["text"])
            total += 2  # role overhead
        return total

    def get_model_name(self) -> str:
        return self.model_name

    def truncate_to_token_limit(self, text: str, max_tokens: int) -> str:
        """Truncate text to fit within a token limit."""
        estimated = self.count_tokens(text)
        if estimated <= max_tokens:
            return text
        # Truncate by character count
        char_limit = max_tokens * _CHARS_PER_TOKEN
        return text[:char_limit] + "\n... [truncated]"
