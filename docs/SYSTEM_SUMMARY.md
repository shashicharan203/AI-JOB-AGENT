# System Summary

## Core Components

### `src/cli.py`
Handles command-line parsing and user interaction. The CLI translates a natural language query into structured parameters and runs the main agent.

### `src/job_agent.py`
Coordinates scraping, aggregation, filtering, export, and report generation.

### `src/scrapers/`
Contains dedicated scrapers for each source. Each scraper returns normalized `Job` objects.

### `src/exporters/`
Implements CSV export and reporting. The CSV exporter now emits Excel-compatible hyperlink formulas for clickable job links.

### `src/models/`
Defines `Job` and `JobCollection` to enforce data quality and provide collection operations.

### `src/utils/query_parser.py`
Parses natural language queries to extract job title and location.

## Output

Search output is saved automatically in the `output/` directory. CSV files are named using the search title and timestamp.

## Logging

Runtime logs are written to `logs/job_agent.log` and help identify scraper or parsing issues.
