# Tool Calling Agent

[![CI](https://github.com/Vanshgupta72/05-tool-calling-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/Vanshgupta72/05-tool-calling-agent/actions/workflows/ci.yml)

A learning-focused LLM agent that uses Hugging Face chat completions to decide when to call local Python functions. The project demonstrates the complete tool-calling loop: tool schemas → model decision → validated local execution → tool result → model response.

## Available tools

| Tool | Purpose |
|---|---|
| `calculate_sum` | Add two finite numbers |
| `calculate_multiply` | Multiply two finite numbers |
| `analyze_student_marks` | Calculate marks summary and subject-wise Pass/Fail results |

The student marks analyzer is also available as a standalone Python CLI/module.

## Architecture

1. The application sends the conversation and JSON function schemas to the inference model.
2. The model may return one or more tool calls.
3. The agent checks each requested function against an explicit allow-list.
4. JSON arguments are parsed and validated; unknown functions, missing fields, extra fields and invalid numbers are rejected.
5. The local Python function executes. Its result (or safe validation error) is added as a tool message with the matching call ID.
6. The updated conversation is sent back to the model.
7. A bounded loop allows multiple rounds, after which the model must return a normal text answer.

```text
User prompt
    |
    v
Hugging Face chat completion + tool schemas
    |
    +---- normal text --------------------------> Final answer
    |
    v
Model tool call(s)
    |
    v
Allow-list + argument validation
    |
    v
Local Python function
    |
    v
Tool result message (matching tool_call_id)
    |
    +---- back to model (bounded number of rounds)
```

## Agent execution sequence

```mermaid
flowchart TD
    A[User prompt and conversation] --> B[Hugging Face chat completion]
    B --> C{Tool calls returned?}
    C -- No --> D[Final assistant response]
    C -- Yes --> E[Allow-list lookup]
    E --> F[Parse and validate arguments]
    F --> G[Execute approved local Python tool]
    G --> H[Append tool result with call ID]
    H --> I{Maximum tool rounds reached?}
    I -- No --> B
    I -- Yes --> J[Stop bounded tool loop]
```

Tool calls are model-generated requests, not trusted commands. The local allow-list and argument validation determine what can execute; this project intentionally does not expose arbitrary shell or code execution.

## Requirements

- Python 3.10+
- Hugging Face account and token with access to a compatible inference provider/model.
- Network access to the Hugging Face Inference API.
- A model/provider combination that supports OpenAI-style function/tool calling. Availability and access can change.

## Setup (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and supply your own Hugging Face token:

```dotenv
HF_TOKEN=hf_your_own_token
HF_MODEL=meta-llama/Llama-3.1-8B-Instruct
HF_PROVIDER=auto
MAX_TOOL_ROUNDS=5
MAX_TOKENS=300
```

Never commit `.env` or paste a real token into source code, notebooks, screenshots or chat. The uploaded archive inspected for this delivery did **not** contain a `.env` file or a live token; `.env.example` contained only a placeholder. If a token was shared elsewhere, revoke it and create a new one.

## Run the agent

Interactive mode:

```powershell
python -m src.main
```

One-shot prompt:

```powershell
python -m src.main --message "What is 25 multiplied by 37?"
```

Ask the agent to use the marks tool:

```powershell
python -m src.main --message "Analyze these marks: Python 80, DBMS 65, AI 30."
```

Choose a different model if your selected provider supports tool calling:

```powershell
python -m src.main --model "your-compatible-model-id" --message "Add 12 and 30."
```

## Run the standalone marks analyzer

```powershell
python -m student_marks_analyzer.main
```

Reuse it in Python:

```python
from student_marks_analyzer.analyzer import analyze_marks

report = analyze_marks({"Python": 80, "DBMS": 65, "AI": 30})
print(report["average"])
```

## Run tests

```powershell
pip install pytest
pytest -q
```

The automated tests use a fake inference client; they do not require an API token or make network requests.

## Configuration

| Variable | Default | Description |
|---|---|---|
| `HF_TOKEN` | — | Hugging Face access token |
| `HF_MODEL` | `meta-llama/Llama-3.1-8B-Instruct` | Inference model ID |
| `HF_PROVIDER` | `auto` | Hugging Face provider selection |
| `MAX_TOOL_ROUNDS` | `5` | Maximum model/tool cycles per user turn |
| `MAX_TOKENS` | `300` | Maximum generated tokens per model request |

## Safety and limitations

- Tool functions run locally in this process. Only explicitly registered functions can be called.
- Model-generated arguments are untrusted input and are validated before execution.
- Do not add arbitrary shell, filesystem, network, database or code-execution tools without a separate threat model, strict authorization, resource limits and audit logging.
- This is a small educational example, not a production agent framework. It has no user authentication, persistent chat history, rate limiting, retries, tracing or cost controls.
- Provider/model tool-call support and API behavior must be verified against your chosen Hugging Face provider at runtime.
