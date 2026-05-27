"""
Data aggregator module for combining, filtering, and sorting job results
from multiple scraping sources.

Orchestrates the full Phase 3 pipeline:
1. Validate raw job data
2. Normalize job fields
3. Deduplicate across sources
4. Sort and filter
"""

from typing import List, Dict, Optional, Tuple, Callable

from src.models.job import Job
from src.models.job_collection import JobCollection
from src.validators.job_validator import JobValidator
from src.processors.normalizer import JobNormalizer
from src.processors.deduplicator import JobDeduplicator
from src.logger import setup_logger

logger = setup_logger(__name__)


class AggregationStats:
    """Tracks statistics for an aggregation run."""

    def __init__(self):
        self.source_counts: Dict[str, int] = {}
        self.valid_count: int = 0
        self.invalid_count: int = 0
        self.after_dedup_count: int = 0
        self.exact_duplicates_removed: int = 0
        self.fuzzy_duplicates_removed: int = 0
        self.merged_count: int = 0
        self.final_count: int = 0

    def total_input_jobs(self) -> int:
        """Return total number of input jobs across all sources."""
        return sum(self.source_counts.values())

    def to_dict(self) -> dict:
        return {
            "source_breakdown": dict(self.source_counts),
            "valid_jobs": self.valid_count,
            "invalid_jobs": self.invalid_count,
            "exact_duplicates_removed": self.exact_duplicates_removed,
            "fuzzy_duplicates_removed": self.fuzzy_duplicates_removed,
            "source_merges": self.merged_count,
            "after_deduplication": self.after_dedup_count,
            "final_count": self.final_count,
        }

    def __repr__(self) -> str:
        return (
            f"AggregationStats("
            f"sources={self.source_counts}, "
            f"valid={self.valid_count}, "
            f"invalid={self.invalid_count}, "
            f"dedup_removed={self.exact_duplicates_removed + self.fuzzy_duplicates_removed}, "
            f"final={self.final_count})"
        )


class SortCriterion:
    """Sorting criterion for aggregator results."""

    TITLE = "title"
    COMPANY = "company"
    LOCATION = "location"
    DATE = "date_posted"
    SOURCE = "source"

    VALID_KEYS = {TITLE, COMPANY, LOCATION, DATE, SOURCE}

    def __init__(self, field: str, reverse: bool = False):
        if field not in self.VALID_KEYS:
            raise ValueError(
                f"Invalid sort field '{field}'. Valid fields: {sorted(self.VALID_KEYS)}"
            )
        self.field = field
        self.reverse = reverse

    def key_func(self) -> Callable[[Job], str]:
        return lambda job: getattr(job, self.field, "") or ""


class DataAggregator:
    """
    Aggregates, processes, and filters job data from multiple sources.

    Pipeline:
    1. **Collect** raw job dictionaries or Job objects from scrapers
    2. **Validate** each job, filtering out invalid entries
    3. **Normalize** fields (title, location, salary, etc.)
    4. **Deduplicate** across platforms (exact + fuzzy)
    5. **Sort** results according to specified criteria
    6. **Return** a JobCollection ready for export
    """

    def __init__(
        self,
        similarity_threshold: Optional[float] = None,
        merge_sources: bool = True,
    ):
        """
        Initialise the data aggregator.

        Args:
            similarity_threshold: Threshold (0-1) for fuzzy deduplication.
                Defaults to the value from config (FUZZY_MATCH_THRESHOLD / 100).
            merge_sources: Whether to merge source attribution for
                cross-platform duplicates (default True).
        """
        self.validator = JobValidator()
        self.normalizer = JobNormalizer()
        self.deduplicator = JobDeduplicator(similarity_threshold)
        self.merge_sources = merge_sources
        self.stats = AggregationStats()

        logger.info(
            f"DataAggregator initialised "
            f"(threshold={self.deduplicator.similarity_threshold:.2f}, "
            f"merge_sources={merge_sources})"
        )

    # ------------------------------------------------------------------
    # Individual pipeline steps
    # ------------------------------------------------------------------

    def validate_jobs(self, jobs: List[Job]) -> Tuple[List[Job], List[Job]]:
        """
        Validate a list of Job objects.

        Args:
            jobs: List of Job objects to validate

        Returns:
            Tuple of (valid_jobs, invalid_jobs)
        """
        valid, invalid = self.validator.filter_valid_jobs(jobs)
        self.stats.valid_count = len(valid)
        self.stats.invalid_count = len(invalid)
        return valid, invalid

    def normalize_jobs(self, jobs: List[Job]) -> List[Job]:
        """
        Normalize a list of Job objects.

        Args:
            jobs: List of Job objects to normalize

        Returns:
            List of normalized Job objects
        """
        return self.normalizer.normalize_jobs(jobs)

    def deduplicate_jobs(self, jobs: List[Job]) -> List[Job]:
        """
        Deduplicate a list of Job objects across sources.

        Args:
            jobs: List of Job objects to deduplicate

        Returns:
            Deduplicated list of Job objects
        """
        deduped, dedup_stats = self.deduplicator.deduplicate(
            jobs, merge_sources=self.merge_sources
        )
        self.stats.exact_duplicates_removed = dedup_stats.exact_removed
        self.stats.fuzzy_duplicates_removed = dedup_stats.fuzzy_removed
        self.stats.merged_count = dedup_stats.merged
        self.stats.after_dedup_count = len(deduped)
        return deduped

    # ------------------------------------------------------------------
    # Full pipeline entry points
    # ------------------------------------------------------------------

    def aggregate(
        self,
        source_jobs: Dict[str, List[Job]],
        sort_by: Optional[List[SortCriterion]] = None,
    ) -> JobCollection:
        """
        Run the full aggregation pipeline on a dictionary of source -> jobs.

        Args:
            source_jobs: Dict mapping source name -> list of Job objects
            sort_by: Optional list of SortCriterion instances for sorting

        Returns:
            JobCollection containing processed, deduplicated jobs
        """
        # Reset stats
        self.stats = AggregationStats()

        # Record source counts
        for source, jobs in source_jobs.items():
            self.stats.source_counts[source] = len(jobs)

        # Combine all jobs
        all_jobs: List[Job] = []
        for source, jobs in source_jobs.items():
            logger.info(f"Received {len(jobs)} jobs from {source}")
            all_jobs.extend(jobs)

        logger.info(f"Total jobs received: {len(all_jobs)}")

        if not all_jobs:
            logger.warning("No jobs to aggregate")
            return JobCollection()

        # Step 1: Validate
        valid_jobs, invalid_jobs = self.validate_jobs(all_jobs)
        if invalid_jobs:
            logger.warning(
                f"{len(invalid_jobs)} invalid jobs excluded "
                f"({len(valid_jobs)} valid remain)"
            )

        if not valid_jobs:
            logger.warning("No valid jobs remaining after validation")
            return JobCollection()

        # Step 2: Normalize
        normalized_jobs = self.normalize_jobs(valid_jobs)

        # Step 3: Deduplicate
        final_jobs = self.deduplicate_jobs(normalized_jobs)

        # Step 4: Sort (optional)
        if sort_by:
            final_jobs = self.apply_sort(final_jobs, sort_by)

        # Build collection
        collection = JobCollection()
        for job in final_jobs:
            collection.add_job(job)

        self.stats.final_count = len(final_jobs)

        logger.info(
            f"Aggregation complete: "
            f"{len(all_jobs)} total -> {self.stats.final_count} final jobs"
        )
        return collection

    def aggregate_from_dicts(
        self,
        source_raw_data: Dict[str, List[dict]],
        sort_by: Optional[List[SortCriterion]] = None,
    ) -> JobCollection:
        """
        Aggregate from raw dictionaries (scraper output) instead of Job objects.

        This is the primary entry point for the pipeline: scrapers return
        dictionaries, which are converted to Job objects, validated,
        normalized, deduplicated, and sorted.

        Args:
            source_raw_data: Dict mapping source name -> list of raw job dicts
            sort_by: Optional list of SortCriterion instances for sorting

        Returns:
            JobCollection containing processed, deduplicated jobs
        """
        # Reset stats
        self.stats = AggregationStats()

        # Normalise dicts before creating Job objects
        all_jobs: List[Job] = []
        for source, raw_jobs in source_raw_data.items():
            self.stats.source_counts[source] = len(raw_jobs)
            logger.info(f"Received {len(raw_jobs)} raw job dicts from {source}")

            for raw in raw_jobs:
                try:
                    new_raw = dict(raw)
                    # Ensure source is set
                    if not new_raw.get("source"):
                        new_raw["source"] = source

                    # Normalise raw data first
                    normalised = self.normalizer.normalize_job_dict(new_raw)

                    # Create Job object (validates required fields via __post_init__)
                    job = Job(
                        title=normalised.get("title", ""),
                        company=normalised.get("company", ""),
                        location=normalised.get("location", "Not Specified"),
                        job_type=normalised.get("job_type", "Full-time"),
                        salary_range=normalised.get("salary_range"),
                        description=normalised.get("description", ""),
                        application_link=normalised.get("application_link", ""),
                        source=normalised.get("source", source),
                        date_posted=normalised.get("date_posted"),
                        experience_required=normalised.get("experience_required"),
                    )
                    all_jobs.append(job)
                except (ValueError, TypeError) as exc:
                    logger.warning(
                        f"Failed to create Job from raw data "
                        f"({raw.get('title', 'unknown')}): {exc}"
                    )
                    self.stats.invalid_count += 1

        logger.info(f"Total Job objects created: {len(all_jobs)}")

        if not all_jobs:
            logger.warning("No valid Job objects could be created from raw data")
            return JobCollection()

        # Step 2: Validate (Job constructor already validates; also run
        #           the richer validator for warnings)
        valid_jobs, invalid_jobs = self.validate_jobs(all_jobs)
        self.stats.invalid_count += len(invalid_jobs)

        if not valid_jobs:
            logger.warning("No valid jobs remaining after validation")
            return JobCollection()

        # Step 3: Deduplicate
        final_jobs = self.deduplicate_jobs(valid_jobs)

        # Step 4: Sort (optional)
        if sort_by:
            final_jobs = self.apply_sort(final_jobs, sort_by)

        # Build collection
        collection = JobCollection()
        for job in final_jobs:
            collection.add_job(job)

        self.stats.final_count = len(final_jobs)

        logger.info(
            f"Aggregation from dicts complete: "
            f"{self.stats.total_input_jobs()} raw dicts -> "
            f"{self.stats.final_count} final jobs"
        )
        return collection

    # ------------------------------------------------------------------
    # Sorting
    # ------------------------------------------------------------------

    @staticmethod
    def apply_sort(
        jobs: List[Job], criteria: List[SortCriterion]
    ) -> List[Job]:
        """
        Apply sorting criteria to a list of jobs.

        Multiple criteria are applied in reverse order to achieve
        multi-key sorting (stable sort).

        Args:
            jobs: List of Job objects
            criteria: Ordered list of SortCriterion instances

        Returns:
            Sorted list of Job objects
        """
        if not criteria:
            return jobs

        sorted_jobs = list(jobs)

        # Apply criteria in reverse order for stable multi-key sort
        for criterion in reversed(criteria):
            key_func = criterion.key_func()
            sorted_jobs.sort(key=key_func, reverse=criterion.reverse)

        logger.debug(
            f"Sorted {len(jobs)} jobs using {len(criteria)} criteria"
        )
        return sorted_jobs

    # ------------------------------------------------------------------
    # Convenience methods
    # ------------------------------------------------------------------

    def aggregate_and_collect(
        self,
        jobs: List[Job],
        sort_by: Optional[List[SortCriterion]] = None,
    ) -> JobCollection:
        """
        Convenience method: process a single combined list of Job objects.

        Args:
            jobs: Combined list of Job objects (all sources)
            sort_by: Optional sorting criteria

        Returns:
            JobCollection with processed jobs
        """
        return self.aggregate(
            source_jobs={"combined": jobs}, sort_by=sort_by
        )

    def aggregate_and_collect_from_dicts(
        self,
        raw_data: List[dict],
        source: str = "combined",
        sort_by: Optional[List[SortCriterion]] = None,
    ) -> JobCollection:
        """
        Convenience method: process a single list of raw job dicts.

        Args:
            raw_data: List of raw job dictionaries
            source: Source name to assign (default "combined")
            sort_by: Optional sorting criteria

        Returns:
            JobCollection with processed jobs
        """
        return self.aggregate_from_dicts(
            {source: raw_data}, sort_by=sort_by
        )

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    def get_stats(self) -> AggregationStats:
        """Return current aggregation statistics."""
        return self.stats

    def reset_stats(self) -> None:
        """Reset aggregation statistics."""
        self.stats = AggregationStats()