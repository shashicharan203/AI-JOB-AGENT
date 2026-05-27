"""
CSV exporter for job listings.
"""

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict

from src.models.job import Job
from src.models.job_collection import JobCollection
from src.logger import setup_logger
from config.config import OUTPUT_DIR

logger = setup_logger(__name__)


class CSVExporter:

    @staticmethod
    def _sanitize_value(value) -> str:
        if value is None:
            return ""

        text = str(value)

        text = "".join(
            c if c in ("\t", "\n", "\r") or c >= " "
            else ""
            for c in text
        )

        text = text.strip()

        return text

    @staticmethod
    def _generate_filename(
        job_title: str,
        timestamp: Optional[datetime] = None,
    ) -> str:

        if timestamp is None:
            timestamp = datetime.now()

        clean_title = "".join(
            c if c.isalnum() or c in (" ", "-", "_")
            else "_"
            for c in job_title
        )

        clean_title = "_".join(clean_title.split())
        clean_title = clean_title.strip("_")[:60]

        ts = timestamp.strftime("%Y%m%d_%H%M%S")

        if clean_title:
            return f"jobs_{clean_title}_{ts}.csv"

        return f"jobs_search_{ts}.csv"

    @classmethod
    def export_jobs(
        cls,
        jobs: List[Job],
        output_dir: Optional[Path] = None,
        filename: Optional[str] = None,
        job_title: str = "search",
        append: bool = False,
    ) -> Path:

        if output_dir is None:
            output_dir = OUTPUT_DIR

        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        if filename is None:
            filename = cls._generate_filename(job_title)

        filepath = output_dir / filename

        rows = []

        for job in jobs:

            row = {
                "Job Title": cls._sanitize_value(
                    getattr(job, "title", "")
                ),

                "Company Name": cls._sanitize_value(
                    getattr(job, "company", "")
                ),

                "Location": cls._sanitize_value(
                    getattr(job, "location", "")
                ),

                "Application Link": cls._sanitize_value(
                    getattr(
                        job,
                        "application_link",
                        getattr(job, "apply_link", "")
                    )
                ),

                "Source": cls._sanitize_value(
                    getattr(job, "source", "")
                ),
            }

            rows.append(row)

        try:

            mode = "a" if append else "w"

            file_exists = (
                filepath.exists()
                and filepath.stat().st_size > 0
            )

            with open(
                filepath,
                mode,
                newline="",
                encoding="utf-8",
            ) as csvfile:

                writer = csv.DictWriter(
                    csvfile,
                    fieldnames=[
                        "Job Title",
                        "Company Name",
                        "Location",
                        "Application Link",
                        "Source",
                    ],
                )

                if not append or not file_exists:
                    writer.writeheader()

                writer.writerows(rows)

            logger.info(
                f"Exported {len(jobs)} jobs to {filepath}"
            )

            return filepath

        except IOError as e:

            logger.error(
                f"Failed to export jobs to CSV: {e}"
            )

            raise

    @classmethod
    def export_collection(
        cls,
        collection: JobCollection,
        output_dir: Optional[Path] = None,
        filename: Optional[str] = None,
        job_title: str = "search",
    ) -> Path:

        return cls.export_jobs(
            collection.jobs,
            output_dir=output_dir,
            filename=filename,
            job_title=job_title,
        )

    @classmethod
    def export_with_summary(
        cls,
        collection: JobCollection,
        output_dir: Optional[Path] = None,
        job_title: str = "search",
    ) -> Dict:

        csv_path = cls.export_collection(
            collection,
            output_dir=output_dir,
            job_title=job_title,
        )

        summary = {
            "total_jobs": len(collection.jobs),
            "csv_file": str(csv_path),
            "export_timestamp": (
                datetime.now().isoformat()
            ),
        }

        logger.info(
            f"Export summary: {json.dumps(summary, indent=2)}"
        )

        return summary

    @classmethod
    def append_to_csv(
        cls,
        jobs: List[Job],
        filepath: Path,
    ) -> None:

        cls.export_jobs(
            jobs,
            output_dir=filepath.parent,
            filename=filepath.name,
            job_title="append",
            append=True,
        )