# SpaceEggz Track 0 — Pre-Flight Graduation Gate

**Status:** Pre-Flight Prep · Not Hiring Evidence  
**Objective:** Prove mechanical fluency in Python 3.12+, strict Pydantic v2 contracts, bounded HTTP error handling, CLI exit semantics, and GitHub Actions CI before entering `ROOM-00`.

## Setup
```bash
uv sync
```

## Run the Mock Server
```bash
uv run python mock_server.py
```

## Run the CLI Validator
```bash
uv run python cli_validator.py --url http://127.0.0.1:8787/v1/triage
echo "Exit code: $?"
```

## Run Tests
```bash
uv run pytest -v
```
