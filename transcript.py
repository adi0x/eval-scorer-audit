"""
Minimal message types for building test transcripts.

These mirror the shape of real eval framework message objects
(like inspect_ai's ChatMessage) without importing the framework.
This keeps the tool dependency-free and runnable anywhere.
"""


class ToolCall:
    """A tool/function call attempted by the model."""

    def __init__(self, id: str, function: str, arguments: dict):
        self.id = id
        self.function = function
        self.arguments = arguments


class AssistantMessage:
    """A message from the model (may contain tool calls and/or text)."""

    def __init__(self, tool_calls=None, text=None, reasoning=None):
        self.role = "assistant"
        self.tool_calls = tool_calls or []
        self.text = text
        self.reasoning = reasoning  # chain-of-thought / thinking content


class ToolResultMessage:
    """The result of executing a tool call."""

    def __init__(self, tool_call_id: str, function: str = "", content: str = "", error: str = None):
        self.role = "tool"
        self.tool_call_id = tool_call_id
        self.function = function
        self.content = content
        self.error = error


class UserMessage:
    """A message from the user/prompt."""

    def __init__(self, text: str):
        self.role = "user"
        self.text = text
