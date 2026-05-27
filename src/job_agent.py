"""
Main JobAgent orchestrator.
"""

from pathlib import Path
from typing import Optional

from src.scrapers.naukri_scraper import NaukriScraper
from src.scrapers.remoteok_scraper import RemoteOKScraper
from src.scrapers.wellfound_scraper import WellFoundScraper

from src.models.job_collection import JobCollection
from src.aggregator import DataAggregator
from src.exporters.csv_exporter import CSVExporter
from src.exporters.report_generator import ReportGenerator
from src.logger import setup_logger

logger = setup_logger(__name__)


class ScrapeResult:
    def __init__(self, source, jobs, success, error=None):
        self.source = source
        self.jobs = jobs
        self.success = success
        self.error = error
        self.count = len(jobs)


class JobAgent:
    def __init__(self):
        self.naukri = None
        self.remoteok = None
        self.wellfound = None

        self.aggregator = DataAggregator()

        self.scrape_results = []
        self.current_job_title = ""
        self.total_jobs_scraped = 0

    def _init_scrapers(self):
        self.naukri = NaukriScraper()
        self.remoteok = RemoteOKScraper()
        self.wellfound = WellFoundScraper()

    def _close_scrapers(self):
        try:
            if self.naukri:
                self.naukri.close()

            if self.remoteok:
                self.remoteok.close()

            if self.wellfound:
                self.wellfound.close()

        except Exception as e:
            logger.warning(e)

    def fetch_from_naukri(self, job_title, pages=1):
        try:
            jobs = self.naukri.scrape(job_title, num_pages=pages)

            logger.info(f"Naukri returned {len(jobs)} jobs")

            return ScrapeResult("Naukri", jobs, True)

        except Exception as e:
            logger.error(e)
            return ScrapeResult("Naukri", [], False, str(e))

    def fetch_from_remoteok(self, job_title):
        try:
            jobs = self.remoteok.fetch(job_title)

            logger.info(f"RemoteOK returned {len(jobs)} jobs")

            return ScrapeResult("RemoteOK", jobs, True)

        except Exception as e:
            logger.error(e)
            return ScrapeResult("RemoteOK", [], False, str(e))

    def fetch_from_wellfound(self, job_title):
        try:
            collection = self.wellfound.search(job_title)

            jobs = collection.jobs

            logger.info(f"WellFound returned {len(jobs)} jobs")

            return ScrapeResult("WellFound", jobs, True)

        except Exception as e:
            logger.error(e)
            return ScrapeResult("WellFound", [], False, str(e))

    def search(
        self,
        job_title,
        location=None,
        pages=1,
        fetch_naukri=True,
        fetch_remoteok=True,
        fetch_wellfound=True,
        export_csv=True,
        show_report=True,
        output_dir=None,
    ):

        self.current_job_title = job_title

        self.scrape_results = []

        print(f"\n[DEBUG] Search Keyword : {job_title}")
        print(f"[DEBUG] Location       : {location}\n")

        self._init_scrapers()

        source_jobs = {}

        if fetch_naukri:
            result = self.fetch_from_naukri(job_title, pages)
            self.scrape_results.append(result)

            if result.jobs:
                source_jobs["Naukri"] = result.jobs

        if fetch_remoteok:
            result = self.fetch_from_remoteok(job_title)
            self.scrape_results.append(result)

            if result.jobs:
                source_jobs["RemoteOK"] = result.jobs

        if fetch_wellfound:
            result = self.fetch_from_wellfound(job_title)
            self.scrape_results.append(result)

            if result.jobs:
                source_jobs["WellFound"] = result.jobs

        self._close_scrapers()

        self.total_jobs_scraped = sum(r.count for r in self.scrape_results)

        collection = self.aggregator.aggregate(source_jobs)

        if False and location:
            filtered_jobs = []

            for job in collection.jobs:
                job_location = str(job.location).lower()

                if (
                    location.lower() in job_location
                    or "remote" in job_location
                    or "india" in job_location
                    or "hybrid" in job_location
                ):
                    filtered_jobs.append(job)

            logger.info(
                f"Filtered {len(collection)} -> {len(filtered_jobs)} jobs"
            )

            if filtered_jobs:
                filtered_collection = JobCollection()
                filtered_collection.add_jobs(filtered_jobs)
                collection = filtered_collection

        csv_path = Path()

        if export_csv:
            csv_path = CSVExporter.export_collection(
                collection,
                output_dir=output_dir,
                job_title=job_title,
            )

        if show_report:
            report = ReportGenerator.generate_report(
                collection=collection,
                job_title=job_title,
                export_path=str(csv_path),
            )

            print(report)

        logger.info(
            f"FINAL JOBS = {len(collection)}"
        )

        return collection, csv_path

    def search_summary(self):
        return {
            "job_title": self.current_job_title,
            "total_scraped": self.total_jobs_scraped,
            "sources": [
                {
                    "source": r.source,
                    "count": r.count,
                    "success": r.success,
                    "error": r.error,
                }
                for r in self.scrape_results
            ],
        }