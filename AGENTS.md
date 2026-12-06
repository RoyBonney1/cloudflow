# CloudFlow engineering instructions

## Development rules

- Use Python 3.12.
- Keep application code inside `src/cloudflow/`.
- Keep automated tests inside `tests/`.
- Work on one milestone at a time.
- Do not implement functionality outside the current milestone.
- Avoid unnecessary dependencies and abstractions.
- Never hardcode credentials or secrets.
- Do not deploy AWS resources without explicit approval.

## Testing requirements

- Write tests for new functionality.
- Cover normal behavior, edge cases and failure scenarios.
- Run `python -m pytest -v`.
- Run `python -m ruff check .`.
- Never claim that tests passed unless they were executed successfully.

## Development workflow

Before implementing changes:

1. Read README.md and AGENTS.md.
2. Explain the proposed implementation.
3. Identify the files that need to change.

After implementing changes:

1. Explain the architectural decisions.
2. Summarize the files changed.
3. Report actual test and linting results.
4. Identify limitations and tradeoffs.

## Current milestone

M0: Project initialization.

Do not proceed to M1 without explicit approval.
