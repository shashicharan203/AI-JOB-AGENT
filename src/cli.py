"""
Command-line interface for the Job Agent.
"""

import sys
import argparse
from pathlib import Path

from src.job_agent import JobAgent
from src.utils.query_parser import QueryParser
from src.logger import setup_logger

logger = setup_logger(__name__)


def parse_cli_args(argv: list = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="job-agent",
        description="Multi-platform job search aggregator",
    )

    parser.add_argument("query", nargs="?")

    parser.add_argument("-l", "--location")

    parser.add_argument(
        "-p",
        "--pages",
        type=int,
        default=1,
    )

    parser.add_argument("--no-csv", action="store_true")
    parser.add_argument("--no-report", action="store_true")

    parser.add_argument("-o", "--output")

    parser.add_argument(
        "-s",
        "--sources",
        default="all",
    )

    parser.add_argument("--version", action="store_true")

    return parser.parse_args(argv)


def _parse_sources(source_str: str) -> dict:
    if source_str.lower() == "all":
        return {
            "fetch_naukri": True,
            "fetch_remoteok": True,
            "fetch_wellfound": True,
        }

    selected = {s.strip().lower() for s in source_str.split(",")}

    return {
        "fetch_naukri": "naukri" in selected,
        "fetch_remoteok": "remoteok" in selected,
        "fetch_wellfound": "wellfound" in selected,
    }


def main(argv: list = None) -> int:
    args = parse_cli_args(argv)

    if args.version:
        from src import __version__
        print(f"Job Agent v{__version__}")
        return 0

    output_dir = Path(args.output) if args.output else None

    query = args.query

    if not query:
        query = input("Enter query: ").strip()

    if not query:
        print("No query provided")
        return 1

    parsed = QueryParser.parse(query)

    extracted_location = parsed.get("location")

    job_title = parsed.get("job_title")

    if not job_title:
        cleaned = query.lower()

        remove_words = [
            "find",
            "jobs",
            "job",
            "in",
            "for",
            "near",
        ]

        for word in remove_words:
            cleaned = cleaned.replace(word, " ")

        if extracted_location:
            cleaned = cleaned.replace(
                extracted_location.lower(),
                " "
            )

        cleaned = " ".join(cleaned.split())

        if "aiml" in cleaned:
            cleaned = "AI ML Engineer"

        job_title = cleaned

    location = args.location or extracted_location

    source_flags = _parse_sources(args.sources)

    agent = JobAgent()

    print("\n" + "=" * 70)
    print("🔍 JOB AGENT")
    print("=" * 70)

    print(f"Original Query  : {query}")
    print(f"Search Keyword  : {job_title}")
    print(f"Location        : {location}")

    print("=" * 70 + "\n")

    try:
        collection, csv_path = agent.search(
            job_title=job_title,
            location=location,
            pages=args.pages,
            export_csv=not args.no_csv,
            show_report=not args.no_report,
            output_dir=output_dir,
            **source_flags,
        )

    except Exception as e:
        print(f"ERROR: {e}")
        logger.error(e, exc_info=True)
        return 1

    summary = agent.search_summary()

    naukri_count = 0
    remoteok_count = 0
    wellfound_count = 0

    for source in summary.get("sources", []):
        name = source["source"].lower()
        count = source.get("count", 0)

        if name == "naukri":
            naukri_count = count

        elif name == "remoteok":
            remoteok_count = count

        elif name == "wellfound":
            wellfound_count = count

    print("\n" + "=" * 70)
    print("SEARCH SUMMARY")
    print("=" * 70)

    print(f"Naukri Jobs     : {naukri_count}")
    print(f"RemoteOK Jobs   : {remoteok_count}")
    print(f"WellFound Jobs  : {wellfound_count}")

    print("-" * 70)

    print(f"Final Jobs      : {len(collection)}")

    if csv_path:
        print(f"CSV Exported    : {csv_path}")

    print("=" * 70 + "\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())