# Quick Start

## Project Overview

AI Job Agent is a terminal-based job search assistant that aggregates job listings from multiple sources using natural language queries. It supports Naukri, RemoteOK, and WellFound, deduplicates results, and exports clean CSV files.

## Prerequisites

- Python 3.11+
- Git (optional, for repository management)

## Setup

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

## Environment Configuration

Copy the example environment file and update values as needed:

```bash
copy .env.example .env
```

If you use WellFound via Firecrawl, set `FIRECRAWL_API_KEY` in `.env`.

## Run a Search

```bash
python main.py "find python developer in bangalore"
```

## Common Options

```bash
python main.py "data scientist in delhi" --pages 2
python main.py "backend engineer" --sources naukri,remoteok
python main.py "frontend developer" --no-csv
python main.py "product manager" --output ./my_results
```

## Output

Export files are written to the `output/` directory by default. The file name is generated using the search title and timestamp.
