"""A bounded, validated tool-calling agent using Hugging Face chat completions."""
import json
import logging
import math
from numbers import Real

from .tool_registry import TOOLS, TOOL_REGISTRY, get_tool_schema
from .config import HF_MODEL, MAX_TOOL_ROUNDS, MAX_TOKENS

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a helpful assistant. Use the available tools when they are useful. "
    "Never claim a tool ran unless a tool result is present in the conversation. "
    "Explain tool results clearly and accurately."
)

def _message_to_dict(message):
    """Convert SDK message objects to plain dictionaries for chat history."""
    if isinstance(message, dict):
        return message
    if hasattr(message, "model_dump"):
        return message.model_dump(exclude_none=True)
    if hasattr(message, "dict"):
        return message.dict(exclude_none=True)
    raise TypeError("The inference client returned an unsupported message object.")

def _parse_arguments(raw_arguments):
    if isinstance(raw_arguments, dict):
        arguments = raw_arguments
    elif isinstance(raw_arguments, str):
        try:
            arguments = json.loads(raw_arguments)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Tool arguments are not valid JSON: {exc.msg}") from exc
    else:
        raise ValueError("Tool arguments must be a JSON object or dictionary.")
    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must decode to a JSON object.")
    return arguments

def _validate_arguments(tool_name, arguments):
    schema = get_tool_schema(tool_name)
    properties = schema.get("properties", {})
    required = schema.get("required", [])
    missing = [key for key in required if key not in arguments]
    extra = [key for key in arguments if key not in properties]
    if missing:
        raise ValueError(f"Missing required arguments: {missing}")
    if extra:
        raise ValueError(f"Unexpected arguments: {extra}")

    if tool_name in {"calculate_sum", "calculate_multiply"}:
        for key in ("a", "b"):
            value = arguments[key]
            if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(float(value)):
                raise ValueError(f"Argument '{key}' must be a finite number.")
    elif tool_name == "analyze_student_marks":
        marks = arguments["subject_marks"]
        if not isinstance(marks, dict) or not marks:
            raise ValueError("'subject_marks' must be a non-empty object.")
        if len(marks) > 50:
            raise ValueError("At most 50 subjects can be analyzed.")
        for subject, value in marks.items():
            if not isinstance(subject, str) or not subject.strip():
                raise ValueError("Subject names must be non-empty strings.")
            if len(subject.strip()) > 80:
                raise ValueError("Subject names must be at most 80 characters.")
            if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(float(value)):
                raise ValueError(f"Marks for '{subject}' must be finite numbers.")
        if "pass_mark" in arguments:
            value = arguments["pass_mark"]
            if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(float(value)):
                raise ValueError("'pass_mark' must be a finite number.")
    return arguments

def execute_tool(tool_name, raw_arguments):
    """Execute one allow-listed tool after validating its name and arguments."""
    if tool_name not in TOOL_REGISTRY:
        raise ValueError(f"Unknown tool requested by model: {tool_name}")
    arguments = _validate_arguments(tool_name, _parse_arguments(raw_arguments))
    return TOOL_REGISTRY[tool_name](**arguments)

def _call_model(client, messages, model, max_tokens):
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
        max_tokens=max_tokens,
        temperature=0,
    )
    if not getattr(response, "choices", None):
        raise RuntimeError("The inference provider returned no response choices.")
    return response.choices[0].message

def _notify_tool_call(callback, tool_name, raw_arguments, result, error):
    """Run optional telemetry without changing the outcome of an executed tool."""
    if callback is None:
        return
    try:
        callback(tool_name, raw_arguments, result, error)
    except Exception:
        # A monitoring hook must never turn a successful tool execution into a false failure.
        logger.exception("Tool-call observer failed for %s.", tool_name)


def run_agent(client, user_message, model=HF_MODEL, max_tool_rounds=MAX_TOOL_ROUNDS,
              max_tokens=MAX_TOKENS, on_tool_call=None):
    """Run a user turn, handling multiple tool calls and bounded follow-up rounds."""
    if not isinstance(user_message, str) or not user_message.strip():
        raise ValueError("User message cannot be empty.")
    if len(user_message) > 10_000:
        raise ValueError("User message must be at most 10000 characters.")
    if not isinstance(model, str) or not model.strip() or len(model) > 200:
        raise ValueError("Model identifier must be a non-empty string of at most 200 characters.")
    if (isinstance(max_tool_rounds, bool) or not isinstance(max_tool_rounds, int)
            or not 1 <= max_tool_rounds <= 10):
        raise ValueError("max_tool_rounds must be an integer between 1 and 10.")
    if (isinstance(max_tokens, bool) or not isinstance(max_tokens, int)
            or not 1 <= max_tokens <= 4096):
        raise ValueError("max_tokens must be an integer between 1 and 4096.")

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message.strip()},
    ]

    for round_index in range(max_tool_rounds + 1):
        assistant_message = _call_model(client, messages, model, max_tokens)
        assistant_dict = _message_to_dict(assistant_message)
        tool_calls = assistant_dict.get("tool_calls") or []

        if not tool_calls:
            content = assistant_dict.get("content")
            if not isinstance(content, str) or not content.strip():
                raise RuntimeError("The model returned neither a tool call nor a text answer.")
            return content.strip()

        # The final allowed model response must be text, not another unresolved tool request.
        if round_index >= max_tool_rounds:
            raise RuntimeError(
                f"Tool-call limit ({max_tool_rounds}) reached before the model produced a final answer."
            )

        if len(tool_calls) > 8:
            raise ValueError("Model returned too many tool calls in one response (maximum 8).")

        call_ids = [item.get("id") for item in tool_calls if isinstance(item, dict)]
        if len(call_ids) != len(tool_calls) or any(
            not isinstance(call_id, str) or not call_id for call_id in call_ids
        ):
            raise ValueError("Model returned a tool call without a valid call ID.")
        if len(set(call_ids)) != len(call_ids):
            raise ValueError("Model returned duplicate tool call IDs.")

        messages.append(assistant_dict)
        for tool_call in tool_calls:
            call_id = tool_call.get("id")
            function_data = tool_call.get("function") or {}
            if not isinstance(function_data, dict):
                raise ValueError("Model returned a tool call with an invalid function payload.")
            tool_name = function_data.get("name")
            raw_arguments = function_data.get("arguments")
            if not isinstance(call_id, str) or not call_id:
                raise ValueError("Model returned a tool call without a valid call ID.")
            if not isinstance(tool_name, str):
                raise ValueError("Model returned a tool call without a function name.")

            try:
                result = execute_tool(tool_name, raw_arguments)
                tool_payload = {"ok": True, "result": result}
                _notify_tool_call(on_tool_call, tool_name, raw_arguments, result, None)
            except (ValueError, TypeError, KeyError) as exc:
                # Return validation feedback without executing invalid tool requests.
                tool_payload = {"ok": False, "error": str(exc)}
                _notify_tool_call(on_tool_call, tool_name, raw_arguments, None, str(exc))
            except Exception:
                # Do not expose provider, filesystem, or implementation details to the model.
                tool_payload = {"ok": False, "error": "Tool execution failed."}
                _notify_tool_call(
                    on_tool_call, tool_name, raw_arguments, None, "Tool execution failed."
                )

            messages.append({
                "role": "tool",
                "tool_call_id": call_id,
                "content": json.dumps(tool_payload, ensure_ascii=False, allow_nan=False),
            })

    raise RuntimeError("Agent stopped without producing a final answer.")
