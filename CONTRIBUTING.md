# Contributing

Thanks for considering a contribution.

## Before opening a pull request

1. Search existing issues and discussions.
2. For a new rule, open an issue describing the real workflow pattern, expected behavior, false-positive risks, and a minimal fixture.
3. Keep the analyzer offline and read-only. Do not execute workflow steps or resolve expressions by running project code.
4. Add positive and negative tests for every rule change.
5. Update the rule table and documentation when behavior changes.

## Development setup

- Python 3.10+
- Git

```bash
python -m venv .venv
# Activate the environment using the command for your shell.
python -m pip install -e '.[dev]'
pytest
ruff check .
```

## Pull requests

- Keep changes focused and explain the user-facing impact.
- Include tests and documentation.
- Do not add network access, telemetry, or secret collection.
- Do not commit credentials, real workflow secrets, or private workflow files.
- Be respectful and follow the Code of Conduct.

All contributions are subject to the MIT license. By submitting a contribution, you agree that it may be distributed under that license.
