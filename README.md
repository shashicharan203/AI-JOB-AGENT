# Job Scraper 🚀

CLI-based job scraping tool that aggregates job listings from Naukri and RemoteOK using natural language queries and exports results to CSV.

---

## Project Overview

This project enables job seekers to run a single search from the command line, fetch listings from multiple job platforms, deduplicate results, and export clean CSV reports for tracking and applications.

Designed for:
- Fast job discovery
- Automation workflows
- CLI-based productivity
- Portfolio demonstration

---

## Features

- Natural language job search queries
- Multi-source job scraping:
  - Naukri
  - RemoteOK
- Automatic deduplication
- CSV export with clickable job links
- Source-level statistics and reporting
- Custom output directory support
- Graceful error handling
- Headless browser support

---

## Setup

Create virtual environment:

```bash
python -m venv .venv
```

Activate environment:

```bash
# Windows
.venv\Scripts\activate

# Linux / Mac
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create environment file:

```bash
copy .env.example .env
```

---

## Usage

### Find AI/ML jobs in Hyderabad

```bash
python main.py "find AIML jobs in hyderabad"
```

### Find Python developer jobs in Bangalore

```bash
python main.py "find python developer in bangalore"
```

### Find remote backend engineer jobs

```bash
python main.py "find remote backend engineer jobs"
```

### Find data scientist jobs in Delhi with multiple pages

```bash
python main.py "data scientist in delhi" --pages 2
```

### Search jobs from specific sources only

```bash
python main.py "backend engineer" --sources naukri,remoteok

### Find remote AI engineer jobs

```bash
python main.py "find remote AI engineer jobs"

## Output

Search results are exported to the `output/` directory as timestamped CSV files.

Example:

```bash
output/jobs_20260527_161018.csv
```

---

## Project Structure

```bash
AI-JOB-AGENT/
│
├── config/
├── docs/
├── src/
│   ├── exporters/
│   ├── models/
│   ├── processors/
│   ├── scrapers/
│   │   ├── naukri_scraper.py
│   │   └── remoteok_scraper.py
│   ├── utils/
│   └── validators/
│
├── tests/
├── tmp_output/
├── main.py
├── requirements.txt
├── README.md
└── .gitignore
```

---

## Tech Stack

- Python
- Playwright
- BeautifulSoup
- Pandas
- Pytest
- GitHub

---
## Future Improvements

- Streamlit dashboard
- Resume tailoring engine
- Gmail automation
- AI-powered application workflows
- Job recommendation engine

---

## Author

Shashi Charan
