# Writing Buddy

AI-powered writing assistant with multiple critique agents.

## Setup

```bash
uv sync
source .venv/bin/activate
alembic upgrade head
```

## Running

```bash
scripts/start_server.sh
```

## Development

```bash
ruff check .
ruff format .
pytest app/tests/ -v
```
