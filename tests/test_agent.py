import json
import pytest
from src.agent import execute_tool, run_agent
from student_marks_analyzer.analyzer import analyze_marks


def test_sum_and_multiply_tools():
    assert execute_tool("calculate_sum", '{"a": 25, "b": 37}') == 62
    assert execute_tool("calculate_multiply", {"a": 25, "b": 37}) == 925


def test_tool_argument_validation():
    with pytest.raises(ValueError, match="Missing required"):
        execute_tool("calculate_sum", {"a": 2})
    with pytest.raises(ValueError, match="Unexpected"):
        execute_tool("calculate_sum", {"a": 2, "b": 3, "c": 4})
    with pytest.raises(ValueError, match="finite number"):
        execute_tool("calculate_sum", {"a": float("nan"), "b": 3})
    with pytest.raises(ValueError, match="Unknown tool"):
        execute_tool("delete_everything", {})


def test_marks_analyzer_tool():
    result = execute_tool("analyze_student_marks", {
        "subject_marks": {"Python": 80, "DBMS": 65, "AI": 30}
    })
    assert result["total"] == 175
    assert result["average"] == pytest.approx(175/3)
    assert result["passed"] == 2
    assert result["failed"] == 1
    with pytest.raises(ValueError, match="between 0 and 100"):
        execute_tool("analyze_student_marks", {"subject_marks": {"Python": 120}})


@pytest.mark.parametrize("bad_mark", [float("nan"), float("inf"), float("-inf")])
def test_standalone_analyzer_rejects_non_finite_marks(bad_mark):
    with pytest.raises(ValueError, match="finite number"):
        analyze_marks({"Python": bad_mark})


@pytest.mark.parametrize("bad_pass_mark", [float("nan"), float("inf"), float("-inf"), True, "33"])
def test_standalone_analyzer_rejects_invalid_pass_mark(bad_pass_mark):
    with pytest.raises(ValueError, match="Pass mark"):
        analyze_marks({"Python": 80}, pass_mark=bad_pass_mark)


class FakeMessage:
    def __init__(self, payload):
        self.payload = payload

    def model_dump(self, exclude_none=True):
        return self.payload


class FakeClient:
    def __init__(self, messages):
        self.messages = list(messages)
        self.requests = []

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        message = self.messages.pop(0)
        return type("Response", (), {
            "choices": [type("Choice", (), {"message": FakeMessage(message)})()]
        })()

    @property
    def chat(self):
        owner = self

        class Completions:
            def create(self, **kwargs):
                return owner._create(**kwargs)

        return type("ChatObj", (), {"completions": Completions()})()


def test_agent_runs_tool_then_returns_final_answer():
    client = FakeClient([
        {"role": "assistant", "tool_calls": [
            {"id": "call_1", "type": "function", "function": {
                "name": "calculate_multiply", "arguments": '{"a": 25, "b": 37}'
            }}
        ]},
        {"role": "assistant", "content": "25 times 37 is 925."}
    ])
    answer = run_agent(client, "What is 25 times 37?")
    assert answer == "25 times 37 is 925."
    assert len(client.requests) == 2
    assert client.requests[1]["messages"][-1]["role"] == "tool"
    payload = json.loads(client.requests[1]["messages"][-1]["content"])
    assert payload == {"ok": True, "result": 925.0}


def test_agent_can_answer_without_tool():
    client = FakeClient([{"role": "assistant", "content": "Hello!"}])
    assert run_agent(client, "Say hello.") == "Hello!"


def test_agent_rejects_empty_prompt():
    with pytest.raises(ValueError, match="cannot be empty"):
        run_agent(FakeClient([]), "  ")


def test_agent_executes_multiple_calls_in_one_assistant_turn():
    client = FakeClient([
        {"role": "assistant", "tool_calls": [
            {"id": "call_sum", "type": "function", "function": {
                "name": "calculate_sum", "arguments": '{"a": 2, "b": 3}'
            }},
            {"id": "call_product", "type": "function", "function": {
                "name": "calculate_multiply", "arguments": '{"a": 4, "b": 5}'
            }}
        ]},
        {"role": "assistant", "content": "The sum is 5 and the product is 20."}
    ])
    answer = run_agent(client, "Add 2 and 3, and multiply 4 and 5.")
    assert answer == "The sum is 5 and the product is 20."
    tool_messages = [m for m in client.requests[1]["messages"] if m["role"] == "tool"]
    assert [m["tool_call_id"] for m in tool_messages] == ["call_sum", "call_product"]
    assert [json.loads(m["content"])["result"] for m in tool_messages] == [5.0, 20.0]


def test_agent_returns_validation_error_to_model():
    client = FakeClient([
        {"role": "assistant", "tool_calls": [
            {"id": "call_bad", "type": "function", "function": {
                "name": "calculate_sum", "arguments": '{"a": 2}'
            }}
        ]},
        {"role": "assistant", "content": "I could not calculate that because the second number was missing."}
    ])
    answer = run_agent(client, "Add two numbers.")
    tool_message = client.requests[1]["messages"][-1]
    assert json.loads(tool_message["content"])["ok"] is False
    assert "Missing required" in json.loads(tool_message["content"])["error"]
    assert answer.startswith("I could not calculate")


def test_agent_enforces_tool_round_limit():
    tool_message = {"role": "assistant", "tool_calls": [
        {"id": "call_1", "type": "function", "function": {
            "name": "calculate_sum", "arguments": '{"a": 1, "b": 2}'
        }}
    ]}
    client = FakeClient([tool_message, tool_message])
    with pytest.raises(RuntimeError, match="Tool-call limit"):
        run_agent(client, "Keep calculating.", max_tool_rounds=1)
