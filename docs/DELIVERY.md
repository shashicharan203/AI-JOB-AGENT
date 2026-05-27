# Delivery Guide

## What Has Changed

This repository has been refactored to support a clean, professional portfolio-ready structure. The main updates include:

- Consolidated source files under `src/`
- Moved documentation into `docs/`
- Centralized CLI entry point at `main.py`
- Removed temporary artifacts and debug output
- Preserved natural language parsing and job scraping workflow
- Improved repository organization for readability and maintainability

## Included Files

- `main.py` — Application entry point
- `requirements.txt` — Python dependencies
- `README.md` — Project overview and usage
- `pytest.ini` — Test discovery configuration
- `docs/` — Project documentation
- `tests/` — Validation and integration tests

## Usage

Run the agent with a simple query:

```bash
python main.py "find product manager jobs in bangalore"
```

For advanced usage, see `docs/QUICK_START.md`.
