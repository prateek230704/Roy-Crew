"""Agent runner — handles LLM query execution with streaming and tool calls.

Designed for LM Studio local inference. Handles model-unloaded errors,
context-size overflows, and connection drops with automatic retry and
message trimming.
"""

import asyncio
import json
from typing import Optional

from colorama import Fore, Style
from openai import AsyncOpenAI

from config.app_config import AppConfig
from config.constants import SYSTEM_PROMPT, MAX_RESPONSE_TOKENS, MAX_CONTEXT_TOKENS
from .model_manager import ModelManager

# Retry settings for LM Studio transient failures
MAX_RETRIES = 3
RETRY_DELAYS = [5, 15, 30]  # seconds between retries

# Phrases that indicate a recoverable LM Studio error
_RECOVERABLE_PHRASES = [
    "model unloaded",
    "model not loaded",
    "context size",
    "context length",
    "too long",
    "exceeded",
    "connection refused",
    "connection reset",
    "server disconnected",
    "502",
    "503",
    "504",
    "timeout",
    "internal server error",
]

# Max characters we'll send per individual message to LM Studio
_MAX_MSG_CHARS = 6000


class AgentRunner:
    """Executes LLM queries with streaming output and MCP tool integration."""

    def __init__(self, mcp_manager=None, knowledge_base=None):
        self.config = AppConfig()
        self.client = self.config.get_client()
        self.model_manager = ModelManager()
        self.mcp_manager = mcp_manager
        self.knowledge_base = knowledge_base

    async def run_query(
        self,
        messages: list[dict],
        system_prompt: Optional[str] = None,
        tools: Optional[list] = None,
        stream: bool = True,
    ) -> str:
        """Execute a query against the LLM with optional streaming."""
        if system_prompt is None:
            system_prompt = SYSTEM_PROMPT

        # Inject RAG context if knowledge base is available
        if self.knowledge_base and messages:
            last_user_msg = None
            for msg in reversed(messages):
                if msg["role"] == "user":
                    last_user_msg = msg.get("content", "")
                    break
            if last_user_msg:
                try:
                    context = await self.knowledge_base.search(last_user_msg)
                    if context:
                        system_prompt += (
                            f"\n\nRelevant knowledge base context:\n{context}"
                        )
                except Exception:
                    pass  # RAG failure shouldn't block the query

        # Build messages with proactive trimming
        full_messages = self._build_trimmed_messages(system_prompt, messages)

        # Get available MCP tools
        available_tools = tools
        if available_tools is None and self.mcp_manager:
            try:
                available_tools = await self.mcp_manager.get_tools_schema()
            except Exception:
                available_tools = None

        kwargs = {
            "model": self.config.get_model(),
            "messages": full_messages,
            "max_tokens": MAX_RESPONSE_TOKENS,
        }
        if available_tools:
            kwargs["tools"] = available_tools

        # Retry loop for LM Studio transient errors
        last_error = None
        for attempt in range(MAX_RETRIES):
            try:
                if stream:
                    return await self._stream_response(**kwargs)
                else:
                    return await self._simple_response(**kwargs)

            except Exception as e:
                last_error = e
                error_str = str(e).lower()

                # Check if this is a recoverable error
                is_recoverable = any(
                    phrase in error_str for phrase in _RECOVERABLE_PHRASES
                )

                if not is_recoverable:
                    raise

                # Context overflow — aggressively trim and retry fast
                is_context_error = any(
                    phrase in error_str
                    for phrase in ["context size", "context length", "too long", "exceeded"]
                )

                if is_context_error:
                    print(
                        f"\n{Fore.YELLOW}[!] Context too large for LM Studio. "
                        f"Trimming history and retrying...{Style.RESET_ALL}"
                    )
                    # Keep system + last 4 messages only
                    if len(kwargs["messages"]) > 5:
                        kwargs["messages"] = (
                            kwargs["messages"][:1]
                            + kwargs["messages"][-4:]
                        )
                    # Also truncate any huge individual messages
                    for msg in kwargs["messages"]:
                        content = msg.get("content")
                        if isinstance(content, str) and len(content) > _MAX_MSG_CHARS:
                            msg["content"] = (
                                content[:_MAX_MSG_CHARS] + "\n... [trimmed]"
                            )
                    await asyncio.sleep(2)
                else:
                    delay = RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)]
                    print(
                        f"\n{Fore.YELLOW}[!] LM Studio error: {e}\n"
                        f"    Retrying in {delay}s... "
                        f"(attempt {attempt + 1}/{MAX_RETRIES})\n"
                        f"    Make sure the model is loaded in LM Studio."
                        f"{Style.RESET_ALL}"
                    )
                    await asyncio.sleep(delay)

        # All retries exhausted
        print(
            f"\n{Fore.RED}[ERROR] LM Studio failed after {MAX_RETRIES} attempts: "
            f"{last_error}{Style.RESET_ALL}"
        )
        return f"[ERROR] LLM request failed: {last_error}"

    def _build_trimmed_messages(
        self, system_prompt: str, messages: list[dict]
    ) -> list[dict]:
        """Build the message list, proactively trimming to fit context window.

        LM Studio / qwen2.5-7b has a limited effective context. We:
        1. Truncate oversized individual messages
        2. Keep only recent messages if total is too large
        """
        system_msg = {"role": "system", "content": system_prompt}

        # Truncate individual messages that are too long
        trimmed = []
        for msg in messages:
            content = msg.get("content")
            if isinstance(content, str) and len(content) > _MAX_MSG_CHARS:
                msg = dict(msg)
                msg["content"] = content[:_MAX_MSG_CHARS] + "\n... [trimmed]"
            trimmed.append(msg)

        # Estimate total tokens
        all_msgs = [system_msg] + trimmed
        estimated_tokens = self.model_manager.count_messages_tokens(all_msgs)

        # Budget: leave room for response
        budget = MAX_CONTEXT_TOKENS - MAX_RESPONSE_TOKENS - 500

        if estimated_tokens <= budget:
            return all_msgs

        # Over budget — trim from the front, keep system + last N
        while len(trimmed) > 4 and estimated_tokens > budget:
            trimmed.pop(0)
            all_msgs = [system_msg] + trimmed
            estimated_tokens = self.model_manager.count_messages_tokens(all_msgs)

        return all_msgs

    async def _stream_response(self, **kwargs) -> str:
        """Stream the LLM response with real-time output."""
        kwargs["stream"] = True
        full_response = ""
        tool_calls_buffer = {}

        stream = await self.client.chat.completions.create(**kwargs)

        async for chunk in stream:
            delta = chunk.choices[0].delta if chunk.choices else None
            if not delta:
                continue

            # Handle text content
            if delta.content:
                print(
                    f"{Fore.GREEN}{delta.content}{Style.RESET_ALL}",
                    end="",
                    flush=True,
                )
                full_response += delta.content

            # Handle tool calls
            if delta.tool_calls:
                for tc in delta.tool_calls:
                    idx = tc.index
                    if idx not in tool_calls_buffer:
                        tool_calls_buffer[idx] = {
                            "id": tc.id or "",
                            "function": {"name": "", "arguments": ""},
                        }
                    if tc.id:
                        tool_calls_buffer[idx]["id"] = tc.id
                    if tc.function:
                        if tc.function.name:
                            tool_calls_buffer[idx]["function"]["name"] = (
                                tc.function.name
                            )
                        if tc.function.arguments:
                            tool_calls_buffer[idx]["function"][
                                "arguments"
                            ] += tc.function.arguments

        # Process any tool calls
        if tool_calls_buffer and self.mcp_manager:
            full_response += await self._process_tool_calls(
                tool_calls_buffer, kwargs.get("messages", []), kwargs
            )

        if full_response:
            print()  # newline after streaming

        return full_response

    async def _simple_response(self, **kwargs) -> str:
        """Get a non-streaming response."""
        response = await self.client.chat.completions.create(**kwargs)
        content = response.choices[0].message.content or ""

        # Handle tool calls in non-streaming mode
        if response.choices[0].message.tool_calls and self.mcp_manager:
            tool_calls_buffer = {}
            for i, tc in enumerate(response.choices[0].message.tool_calls):
                tool_calls_buffer[i] = {
                    "id": tc.id,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
            content += await self._process_tool_calls(
                tool_calls_buffer, kwargs.get("messages", []), kwargs
            )

        return content

    async def _process_tool_calls(
        self, tool_calls_buffer: dict, messages: list, kwargs: dict
    ) -> str:
        """Process MCP tool calls and return combined results."""
        additional_response = ""

        for idx in sorted(tool_calls_buffer.keys()):
            tc = tool_calls_buffer[idx]
            func_name = tc["function"]["name"]
            func_args_str = tc["function"]["arguments"]

            print(
                f"\n{Fore.CYAN}[TOOL CALL] {func_name}{Style.RESET_ALL}",
                flush=True,
            )

            try:
                func_args = json.loads(func_args_str) if func_args_str else {}
            except json.JSONDecodeError:
                func_args = {}

            # Execute via MCP
            try:
                result = await self.mcp_manager.execute_tool(func_name, func_args)
                result_str = str(result) if result else "No output"
                print(
                    f"{Fore.YELLOW}[TOOL RESULT] {result_str[:500]}"
                    f"{'...' if len(result_str) > 500 else ''}{Style.RESET_ALL}"
                )

                # Feed result back to LLM for interpretation
                follow_up_messages = messages[-4:] + [
                    {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": tc["id"],
                                "type": "function",
                                "function": {
                                    "name": func_name,
                                    "arguments": func_args_str,
                                },
                            }
                        ],
                    },
                    {
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": result_str[:3000],  # cap tool output
                    },
                ]

                follow_up_kwargs = {
                    k: v for k, v in kwargs.items() if k != "stream"
                }
                follow_up_kwargs["messages"] = follow_up_messages
                follow_up_kwargs["stream"] = False

                follow_up = await self.client.chat.completions.create(
                    **follow_up_kwargs
                )
                follow_up_content = follow_up.choices[0].message.content or ""
                if follow_up_content:
                    print(f"\n{Fore.GREEN}{follow_up_content}{Style.RESET_ALL}")
                    additional_response += "\n" + follow_up_content

            except Exception as e:
                error_msg = f"Tool execution error: {e}"
                print(f"{Fore.RED}[ERROR] {error_msg}{Style.RESET_ALL}")
                additional_response += f"\n{error_msg}"

        return additional_response
