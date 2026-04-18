# Sanapeli — Agent Instructions

## Quick start

```bash
source .venv/bin/activate
sanapeli                          # play the game
pytest tests/ -v --cov=src/sanapeli  # run tests
ruff check src/ tests/ && ruff format --check src/ tests/ && mypy --config-file mypy.ini src/  # verify
```

## Architecture

- `src/sanapeli/` — package: `db.py` (sqlite helpers), `word_chain.py` (`WordChain` game logic), `cli.py` (terminal loop)
- `sanapeli.db` — real Finnish word database (104k words); tests use this file directly via fixture
- `pyproject.toml` — all tool configs live here (ruff, mypy, pytest); `ruff.toml` has isort settings

## Gotchas

- Tests hit the real `sanapeli.db` — do not delete or modify it during testing.
- `mypy.ini` excludes `tests/` from strict type checking.
- `ruff.toml` is a separate file from `pyproject.toml` (isort config only).
- The `sanapeli` CLI command requires the venv to be activated.
- Python 3.11+ required (enforced by `pyproject.toml` and mypy config).
