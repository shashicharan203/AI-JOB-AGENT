# Natural Language Guide

## How It Works

The agent uses a lightweight natural language parser to extract structured search parameters from a user query. The parser identifies:

- Job title or role
- Location
- Optional filters such as remote work or experience level

## Supported Query Formats

Examples:

- `find aiml jobs in hyderabad`
- `data scientist positions in bangalore`
- `backend engineer in mumbai`
- `frontend developer remote`
- `pm roles in delhi`

## Parsing Strategy

The parser performs the following steps:

1. Normalize the query text.
2. Detect location keywords like `in`, `at`, `remote`, and city names.
3. Remove location phrases from the query.
4. Match the remaining terms against a dictionary of normalized job titles.

## Result Output

The parser returns a structure like:

```python
{
  "job_title": "Data Scientist",
  "location": "Bangalore",
  "raw_query": "find data scientist jobs in bangalore"
}
```

## Supported Locations

The parser recognizes common Indian cities and remote patterns, including:

- Bangalore / Bengaluru
- Mumbai
- Delhi / Delhi NCR
- Hyderabad
- Pune
- Chennai
- Kolkata
- Gurgaon
- Noida
- Remote / WFH

## Extending the Parser

To add new roles or cities, update `src/utils/query_parser.py`:

- `JOB_TITLES`
- `COMMON_LOCATIONS`

This keeps search behavior consistent while preserving flexibility.
