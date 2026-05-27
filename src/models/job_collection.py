"""
Collection class for storing and filtering Job objects.
"""

from typing import List
from src.models.job import Job


class JobCollection:
    """
    Container for Job objects with helper filtering methods.
    """

    def __init__(self):
        self.jobs: List[Job] = []

    def __len__(self):
        return len(self.jobs)

    def __iter__(self):
        return iter(self.jobs)

    @property
    def source_counts(self):
        counts = {}

        for job in self.jobs:
            source = getattr(job, "source", "Unknown")

            if source not in counts:
                counts[source] = 0

            counts[source] += 1

        return counts

    def add_job(self, job: Job):
        self.jobs.append(job)

    def add_jobs(self, jobs: List[Job]):
        self.jobs.extend(jobs)

    def get_by_location(self, location: str):
        """Flexible location matching."""

        location = location.lower()

        filtered = []

        for job in self.jobs:
            job_location = str(job.location).lower()

            if (
                location in job_location
                or "remote" in job_location
                or "india" in job_location
                or "hybrid" in job_location
            ):
                filtered.append(job)

        return filtered

    def get_by_company(self, company: str):
        company = company.lower()

        return [
            job
            for job in self.jobs
            if company in str(job.company).lower()
        ]

    def get_remote_jobs(self):
        return [
            job
            for job in self.jobs
            if "remote" in str(job.location).lower()
        ]

    def to_list(self):
        return self.jobs

    def get_summary(self):
        return {
            "total_jobs": len(self.jobs),
            "source_counts": self.source_counts,
        }