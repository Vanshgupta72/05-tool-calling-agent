# Contributing

Contributions focused on safety, predictable tool execution, tests, and documentation are welcome.

## Development checks

1. Create and activate a Python virtual environment.
2. Install dependencies: `python -m pip install -r requirements.txt`.
3. Run the offline test suite: `python -m pytest -q`.

The tests use fake inference behaviour and should not require a live model API token.

## Pull requests

- Keep changes small and explain the expected behaviour.
- Add tests for invalid arguments, failure paths, and tool-call limits where relevant.
- Preserve the tool allowlist and validation boundaries.
- Never commit API keys, local environment files, or personal data.
- Document any new tool, permission, or external service requirement.
