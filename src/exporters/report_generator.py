"""
Report generator for job listing exports.

Generates summary reports with total jobs, per-source breakdown, filtering
criteria, timestamps, and metadata. Reports are displayed in console and
optionally saved to text files.
"""

from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List

from src.models.job_collection import JobCollection
from src.logger import setup_logger
from config.config import OUTPUT_DIR

logger = setup_logger(__name__)


class ReportGenerator:
    """
    Generates human-readable summary reports for job collections.

    Features:
    - Summary report with total jobs and per-source breakdown
    - Filtering criteria and search metadata
    - Timestamp and export metadata
    - Console display with formatted output
    - Optional file export (.txt)
    """

    @staticmethod
    def _format_separator(char: str = "=", width: int = 60) -> str:
        """Return a separator line."""
        return char * width

    @staticmethod
    def _format_header(title: str, width: int = 60) -> str:
        """Return a formatted header block."""
        sep = "=" * width
        return f"{sep}\n  {title}\n{sep}"

    @staticmethod
    def _format_section(title: str, width: int = 60) -> str:
        """Return a section header."""
        return f"\n{'-' * width}\n  {title}\n{'-' * width}"

    # ------------------------------------------------------------------
    # Report generation
    # ------------------------------------------------------------------

    @classmethod
    def generate_report(
        cls,
        collection: JobCollection,
        job_title: str = "search",
        filters: Optional[Dict[str, Any]] = None,
        additional_metadata: Optional[Dict[str, Any]] = None,
        export_path: Optional[str] = None,
    ) -> str:
        """
        Generate a formatted summary report for a job collection.

        Args:
            collection: JobCollection with job data
            job_title: The job title/keyword that was searched
            filters: Optional dict of filter criteria used
            additional_metadata: Optional extra metadata to include
            export_path: Optional path to the exported CSV (included in report)

        Returns:
            Formatted report string
        """
        now = datetime.now()
        lines: List[str] = []

        # Header
        lines.append(cls._format_header("JOB SEARCH REPORT"))
        lines.append("")

        # Basic info
        lines.append(f"  Generated At  : {now.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"  Search Query   : {job_title}")
        lines.append(f"  Total Jobs     : {len(collection)}")

        # Source breakdown
        lines.append(cls._format_section("SOURCE BREAKDOWN"))
        sources = collection.source_counts if collection.source_counts else {}
        if sources:
            for source, count in sorted(sources.items()):
                pct = (count / len(collection) * 100) if len(collection) > 0 else 0
                lines.append(f"  {source:20s} : {count:4d} ({pct:5.1f}%)")
            lines.append(f"  {'TOTAL':20s} : {len(collection):4d} (100%)")
        else:
            lines.append("  No jobs found")

        # Collection stats
        lines.append(cls._format_section("COLLECTION STATISTICS"))
        summary = collection.get_summary()
        lines.append(f"  Unique Companies : {summary.get('unique_companies', 0)}")
        lines.append(f"  Unique Locations : {summary.get('unique_locations', 0)}")
        lines.append(f"  Job Types        : {summary.get('job_types', [])}")

        # Filters (if any)
        if filters:
            lines.append(cls._format_section("FILTERS APPLIED"))
            for key, value in filters.items():
                lines.append(f"  {key:20s} : {value}")

        # Metadata
        lines.append(cls._format_section("METADATA"))
        lines.append(f"  Collection Created : {summary.get('collection_created_at', 'N/A')}")
        lines.append(f"  Report Generated   : {now.isoformat()}")
        lines.append(f"  Total Jobs in Collection : {len(collection)}")

        if additional_metadata:
            for key, value in additional_metadata.items():
                lines.append(f"  {key:20s} : {value}")

        # Export file
        if export_path:
            lines.append(cls._format_section("EXPORT"))
            lines.append(f"  Exported To : {export_path}")

        # Footer
        lines.append("")
        lines.append(cls._format_separator("="))
        lines.append("")

        report = "\n".join(lines)
        logger.info(f"Report generated for '{job_title}' ({len(collection)} jobs)")
        return report

    # ------------------------------------------------------------------
    # Display to console
    # ------------------------------------------------------------------

    @classmethod
    def display_report(
        cls,
        collection: JobCollection,
        job_title: str = "search",
        filters: Optional[Dict[str, Any]] = None,
        additional_metadata: Optional[Dict[str, Any]] = None,
        export_path: Optional[str] = None,
    ) -> None:
        """
        Generate and print a report to the console.

        Args:
            collection: JobCollection with job data
            job_title: The job title/keyword that was searched
            filters: Optional dict of filter criteria used
            additional_metadata: Optional extra metadata to include
            export_path: Optional path to the exported CSV
        """
        report = cls.generate_report(
            collection=collection,
            job_title=job_title,
            filters=filters,
            additional_metadata=additional_metadata,
            export_path=export_path,
        )
        print(report)

    # ------------------------------------------------------------------
    # Save report to file
    # ------------------------------------------------------------------

    @classmethod
    def save_report(
        cls,
        collection: JobCollection,
        output_dir: Optional[Path] = None,
        job_title: str = "search",
        filters: Optional[Dict[str, Any]] = None,
        additional_metadata: Optional[Dict[str, Any]] = None,
        export_path: Optional[str] = None,
        filename: Optional[str] = None,
    ) -> Path:
        """
        Generate a report and save it to a text file.

        Args:
            collection: JobCollection with job data
            output_dir: Directory to save report (defaults to config OUTPUT_DIR)
            job_title: The job title/keyword that was searched
            filters: Optional dict of filter criteria used
            additional_metadata: Optional extra metadata to include
            export_path: Optional path to the exported CSV
            filename: Custom filename (auto-generated if None)

        Returns:
            Path to the saved report file
        """
        if output_dir is None:
            output_dir = OUTPUT_DIR

        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        if filename is None:
            now = datetime.now()
            ts = now.strftime("%Y%m%d_%H%M%S")

            # Clean job title for filename
            clean_title = "".join(
                c if c.isalnum() or c in (" ", "-", "_") else "_" for c in job_title
            )
            clean_title = "_".join(clean_title.split())[:60]
            clean_title = clean_title.strip("_")

            if clean_title:
                filename = f"report_{clean_title}_{ts}.txt"
            else:
                filename = f"report_search_{ts}.txt"

        filepath = output_dir / filename

        report = cls.generate_report(
            collection=collection,
            job_title=job_title,
            filters=filters,
            additional_metadata=additional_metadata,
            export_path=export_path,
        )

        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(report)
            logger.info(f"Report saved to {filepath}")
            return filepath
        except IOError as e:
            logger.error(f"Failed to save report to {filepath}: {e}")
            raise

    # ------------------------------------------------------------------
    # Quick summary
    # ------------------------------------------------------------------

    @classmethod
    def quick_summary(cls, collection: JobCollection, job_title: str = "search") -> str:
        """
        Generate a one-line summary string.

        Useful for logging or CLI feedback.

        Args:
            collection: JobCollection with job data
            job_title: The job title/keyword that was searched

        Returns:
            Single-line summary string
        """
        sources = collection.source_counts if collection.source_counts else {}
        source_str = ", ".join(
            f"{src}: {cnt}" for src, cnt in sorted(sources.items())
        )
        return (
            f"Found {len(collection)} job(s) for '{job_title}' | "
            f"Sources: {source_str if source_str else 'none'}"
        )