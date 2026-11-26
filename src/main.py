"""Interactive CLI entry point for the tool-calling agent."""
import argparse
import os
from huggingface_hub import InferenceClient
from .config import HF_TOKEN, HF_MODEL, HF_PROVIDER, MAX_TOOL_ROUNDS, MAX_TOKENS
from .agent import run_agent

def _print_tool_call(name, arguments, result, error):
    print(f"\n[Tool requested] {name}")
    print(f"[Arguments] {arguments}")
    if error:
        print(f"[Tool validation error] {error}")
    else:
        print(f"[Tool result] {result}")

def build_client():
    if not HF_TOKEN:
        raise RuntimeError(
            "HF_TOKEN is missing. Copy .env.example to .env and add a Hugging Face token."
        )
    return InferenceClient(token=HF_TOKEN, provider=HF_PROVIDER)

def main():
    parser = argparse.ArgumentParser(description="Interactive Hugging Face tool-calling agent.")
    parser.add_argument("--model", default=HF_MODEL, help="Inference model ID.")
    parser.add_argument("--message", help="Run one prompt and exit; otherwise start interactive mode.")
    parser.add_argument("--max-tool-rounds", type=int, default=MAX_TOOL_ROUNDS)
    args = parser.parse_args()
    if args.max_tool_rounds < 1:
        parser.error("--max-tool-rounds must be at least 1.")

    client = build_client()
    if args.message:
        print("AI:", run_agent(
            client, args.message, model=args.model,
            max_tool_rounds=args.max_tool_rounds, max_tokens=MAX_TOKENS,
            on_tool_call=_print_tool_call
        ))
        return

    print("Tool Calling Agent")
    print("Type 'exit' or 'quit' to stop.\n")
    while True:
        try:
            prompt = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if prompt.casefold() in {"exit", "quit"}:
            print("Goodbye!")
            break
        if not prompt:
            continue
        try:
            answer = run_agent(
                client, prompt, model=args.model,
                max_tool_rounds=args.max_tool_rounds, max_tokens=MAX_TOKENS,
                on_tool_call=_print_tool_call
            )
            print(f"\nAI: {answer}\n")
        except Exception as exc:
            print(f"\nAgent error: {exc}\n")

if __name__ == "__main__":
    main()
