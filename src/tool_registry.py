"""Tool schemas and the allow-listed local function registry."""
from tools.calculator import calculate_sum, calculate_multiply
from tools.marks_tools import analyze_student_marks

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calculate_sum",
            "description": "Add two finite real numbers and return their sum.",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number", "description": "First number."},
                    "b": {"type": "number", "description": "Second number."}
                },
                "required": ["a", "b"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_multiply",
            "description": "Multiply two finite real numbers and return their product.",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number", "description": "First factor."},
                    "b": {"type": "number", "description": "Second factor."}
                },
                "required": ["a", "b"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_student_marks",
            "description": "Analyze up to 50 subjects, each with a name of at most 80 characters, and calculate total/average/minimum/maximum and pass/fail counts.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subject_marks": {
                        "type": "object",
                        "description": "Mapping of at most 50 subject names (maximum 80 characters each) to numeric marks from 0 to 100.",
                        "additionalProperties": {"type": "number"}
                    },
                    "pass_mark": {
                        "type": "number",
                        "description": "Minimum passing mark; defaults to 33."
                    }
                },
                "required": ["subject_marks"],
                "additionalProperties": False
            }
        }
    }
]

TOOL_REGISTRY = {
    "calculate_sum": calculate_sum,
    "calculate_multiply": calculate_multiply,
    "analyze_student_marks": analyze_student_marks,
}

def get_tool_schema(name):
    """Return the public function schema for a registered tool."""
    for item in TOOLS:
        if item["function"]["name"] == name:
            return item["function"]["parameters"]
    raise KeyError(f"Tool '{name}' is not registered.")
