# AI Job Agent

AI Job Agent is a terminal-based job search assistant that aggregates job listings from multiple platforms using natural language queries.

## Project Overview

This project enables job seekers to run a single search from the command line, fetch listings from multiple sources, deduplicate results, and export a clean CSV report. It is designed for fast prototyping and portfolio demonstration.

## Features

- Natural language query parsing
- Multi-source job scraping: Naukri, RemoteOK, WellFound
- Automatic deduplication
- CSV export with clickable application links for Excel
- Source-level statistics and reporting
- Custom output directory support
- Graceful error handling when a source fails

## Setup

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

Create your environment file:

```bash
copy .env.example .env
```

If you want WellFound support, set `FIRECRAWL_API_KEY` in `.env`.

## Usage

Run a search using a natural language query:

```bash
python main.py "find python developer in bangalore"
```

Common options:

```bash
python main.py "data scientist in delhi" --pages 2
python main.py "backend engineer" --sources naukri,remoteok
python main.py "frontend developer" --no-csv
python main.py "product manager" --output ./my_results
```

## Output

Search results are exported to the `output/` directory. Filenames are generated automatically using the job title and timestamp.

## Architecture

The project follows a modular design with clear separation between:

- CLI parsing (`src/cli.py`)
- Job orchestration (`src/job_agent.py`)
- Scraper adapters (`src/scrapers/`)
- Data models (`src/models/`)
- Exporters and reporting (`src/exporters/`)
- Query parsing utilities (`src/utils/`)

## Testing

Run the test suite:

```bash
pytest
```

Or execute individual validation scripts:

```bash
pytest tests/test_natural_language.py
pytest tests/test_end_to_end.py
pytest tests/test_api_key.py
```

## Documentation

Detailed guides are available in the `docs/` directory:

- `docs/QUICK_START.md`
- `docs/NATURAL_LANGUAGE_GUIDE.md`
- `docs/IMPLEMENTATION_COMPLETE.md`
- `docs/DELIVERY.md`
- `docs/REQUIREMENTS_MET.md`
- `docs/SYSTEM_SUMMARY.md`

## Future Roadmap

- Add support for more job portals
- Add web dashboard for job tracking
- Add scheduled search automation
- Add richer CSV/XLSX export options
- Add pagination and filtering enhancements

## Screenshots

Replace this section with actual terminal output screenshots once available.

## License

This project is intended for portfolio and learning purposes.
