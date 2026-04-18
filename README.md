# Sanapeli

Finnish word chain game.

## Rules

- Each new word must start with the last 2 letters of the previous word.
- Words cannot be reused within a game.
- Words must exist in the Finnish word database (104,307 words).
- Type `hint` for a suggestion, `quit` or `q` to end.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Play

Activate the virtual environment first, then run:

```bash
source .venv/bin/activate
sanapeli
```

Alternatively, run without activating:

```bash
.venv/bin/sanapeli
```

Or via Python directly:

```bash
python -m sanapeli.cli
```

## Development

```bash
ruff check src/ tests/        # lint
ruff format --check src/ tests/  # format
mypy --config-file mypy.ini src/  # type check
pytest tests/ -v --cov=src/sanapeli  # test with coverage
