"""
Deduplication processor for job listings.

Removes exact duplicates (by URL) and near-duplicate jobs (fuzzy matching
on company + title). Also supports merging source attribution when the same
job appears on multiple platforms.
"""

from difflib import SequenceMatcher
from typing import List, Set, Tuple, Dict, Optional

from src.models.job import Job
from src.logger import setup_logger
from config.config import FUZZY_MATCH_THRESHOLD

logger = setup_logger(__name__)


class DeduplicationStats:
    """Tracks statistics for a deduplication run."""

    def __init__(self, initial_count: int = 0):
        self.initial_count: int = initial_count
        self.exact_removed: int = 0
        self.fuzzy_removed: int = 0
        self.merged: int = 0
        self.final_count: int = initial_count

    @property
    def total_removed(self) -> int:
        return self.exact_removed + self.fuzzy_removed

    def to_dict(self) -> dict:
        return {
            "initial_count": self.initial_count,
            "exact_duplicates_removed": self.exact_removed,
            "fuzzy_duplicates_removed": self.fuzzy_removed,
            "merged_entries": self.merged,
            "total_removed": self.total_removed,
            "final_count": self.final_count,
        }

    def __repr__(self) -> str:
        return (
            f"DeduplicationStats("
            f"initial={self.initial_count}, "
            f"exact_removed={self.exact_removed}, "
            f"fuzzy_removed={self.fuzzy_removed}, "
            f"final={self.final_count})"
        )


class JobDeduplicator:
    """
    Deduplication engine for job listings.

    Strategies:
    1. **Exact deduplication** – removes jobs with identical application URLs.
    2. **Fuzzy deduplication** – removes jobs where both company name and job
       title exceed a configurable similarity threshold.
    3. **Source merging** – when the same job is found on multiple platforms,
       the source attribution is merged (e.g. "Naukri, RemoteOK") rather than
       discarding the duplicate entirely.
    """

    def __init__(self, similarity_threshold: Optional[float] = None):
        """
        Initialise the deduplicator.

        Args:
            similarity_threshold: Similarity score (0–1) above which two jobs
                are considered duplicates. Defaults to FUZZY_MATCH_THRESHOLD/100.
        """
        if similarity_threshold is None:
            # Config stores threshold as 0-100 integer; convert to 0-1 float
            self.similarity_threshold = FUZZY_MATCH_THRESHOLD / 100.0
        else:
            self.similarity_threshold = float(similarity_threshold)

        logger.debug(
            f"JobDeduplicator initialised with threshold={self.similarity_threshold:.2f}"
        )

    # ------------------------------------------------------------------
    # Similarity helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _similarity(a: str, b: str) -> float:
        """
        Compute string similarity using SequenceMatcher.

        Args:
            a: First string
            b: Second string

        Returns:
            Similarity ratio between 0.0 and 1.0
        """
        if not a and not b:
            return 1.0
        if not a or not b:
            return 0.0
        return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()

    @staticmethod
    def _normalise_url(url: str) -> str:
        """
        Normalise a URL for comparison by lower-casing and stripping
        trailing slashes and common tracking parameters.
        """
        url = url.lower().strip().rstrip("/")
        # Strip common UTM / tracking query params
        for sep in ("?utm_", "&utm_", "?ref=", "&ref="):
            idx = url.find(sep)
            if idx != -1:
                url = url[:idx]
        return url

    def are_exact_duplicates(self, job1: Job, job2: Job) -> bool:
        """
        Check whether two jobs share the same application URL.

        Args:
            job1: First job
            job2: Second job

        Returns:
            True if URLs match after normalisation
        """
        return (
            self._normalise_url(job1.application_link)
            == self._normalise_url(job2.application_link)
        )

    def are_fuzzy_duplicates(self, job1: Job, job2: Job) -> bool:
        """
        Check whether two jobs are near-duplicates using fuzzy matching.

        Both company name AND job title must exceed the similarity threshold.

        Args:
            job1: First job
            job2: Second job

        Returns:
            True if jobs are considered near-duplicates
        """
        title_sim = self._similarity(job1.title, job2.title)
        company_sim = self._similarity(job1.company, job2.company)
        return title_sim >= self.similarity_threshold and company_sim >= self.similarity_threshold

    # ------------------------------------------------------------------
    # Exact deduplication
    # ------------------------------------------------------------------

    def remove_exact_duplicates(
        self, jobs: List[Job]
    ) -> Tuple[List[Job], int]:
        """
        Remove jobs with identical application URLs.

        The first occurrence is kept; subsequent duplicates are discarded.

        Args:
            jobs: Input list of Job objects

        Returns:
            Tuple of (deduplicated_jobs, number_removed)
        """
        seen_urls: Set[str] = set()
        unique: List[Job] = []
        removed = 0

        for job in jobs:
            norm_url = self._normalise_url(job.application_link)
            if norm_url not in seen_urls:
                seen_urls.add(norm_url)
                unique.append(job)
            else:
                removed += 1
                logger.debug(
                    f"Exact duplicate removed: '{job.title}' @ '{job.company}' "
                    f"[{job.source}] — URL: {job.application_link}"
                )

        logger.info(f"Exact deduplication: {removed} duplicates removed from {len(jobs)} jobs")
        return unique, removed

    # ------------------------------------------------------------------
    # Fuzzy deduplication
    # ------------------------------------------------------------------

    def remove_fuzzy_duplicates(
        self, jobs: List[Job]
    ) -> Tuple[List[Job], int]:
        """
        Remove near-duplicate jobs using fuzzy title + company matching.

        The first occurrence is kept; subsequent near-duplicates are discarded.

        Args:
            jobs: Input list of Job objects (should already be exact-deduplicated)

        Returns:
            Tuple of (deduplicated_jobs, number_removed)
        """
        unique: List[Job] = []
        removed = 0

        for job in jobs:
            is_dup = False
            for existing in unique:
                if self.are_fuzzy_duplicates(job, existing):
                    is_dup = True
                    removed += 1
                    logger.debug(
                        f"Fuzzy duplicate removed: '{job.title}' @ '{job.company}' "
                        f"[{job.source}] matches '{existing.title}' @ '{existing.company}' "
                        f"[{existing.source}]"
                    )
                    break
            if not is_dup:
                unique.append(job)

        logger.info(f"Fuzzy deduplication: {removed} near-duplicates removed from {len(jobs)} jobs")
        return unique, removed

    # ------------------------------------------------------------------
    # Source merging
    # ------------------------------------------------------------------

    def merge_sources(self, jobs: List[Job]) -> Tuple[List[Job], int]:
        """
        Merge source attribution for jobs that appear on multiple platforms.

        When two jobs are near-duplicates (same company + title), instead of
        discarding the duplicate the source of the duplicate is appended to
        the kept job's source field (e.g. "Naukri, RemoteOK").

        Exact URL duplicates are still removed (only the first URL is kept).

        Args:
            jobs: Input list of Job objects

        Returns:
            Tuple of (merged_jobs, number_of_merges_performed)
        """
        unique: List[Job] = []
        merges = 0

        for job in jobs:
            matched = False
            for existing in unique:
                if self.are_fuzzy_duplicates(job, existing):
                    # Merge source attribution
                    existing_sources = {s.strip() for s in existing.source.split(",")}
                    if job.source not in existing_sources:
                        existing.source = f"{existing.source}, {job.source}"
                        merges += 1
                        logger.debug(
                            f"Merged source: '{job.title}' @ '{job.company}' "
                            f"-> sources now: {existing.source}"
                        )
                    matched = True
                    break
            if not matched:
                unique.append(job)

        logger.info(f"Source merging: {merges} merges performed, {len(unique)} unique jobs remain")
        return unique, merges

    # ------------------------------------------------------------------
    # Main deduplication pipeline
    # ------------------------------------------------------------------

    def deduplicate(
        self,
        jobs: List[Job],
        remove_fuzzy: bool = True,
        merge_sources: bool = False,
    ) -> Tuple[List[Job], DeduplicationStats]:
        """
        Run the full deduplication pipeline.

        Pipeline:
        1. Exact deduplication (by URL)
        2. Fuzzy deduplication (by company + title similarity) — optional
        3. Source merging — optional (mutually exclusive with fuzzy removal)

        Args:
            jobs: List of Job objects to deduplicate
            remove_fuzzy: Whether to remove fuzzy duplicates (default True)
            merge_sources: Whether to merge source attribution instead of
                removing fuzzy duplicates (overrides remove_fuzzy if True)

        Returns:
            Tuple of (deduplicated_jobs, DeduplicationStats)
        """
        stats = DeduplicationStats(initial_count=len(jobs))

        if not jobs:
            logger.info("Deduplication called with empty job list")
            return jobs, stats

        # Step 1: Exact deduplication
        jobs, stats.exact_removed = self.remove_exact_duplicates(jobs)

        # Step 2: Fuzzy deduplication OR source merging
        if merge_sources:
            jobs, stats.merged = self.merge_sources(jobs)
        elif remove_fuzzy:
            jobs, stats.fuzzy_removed = self.remove_fuzzy_duplicates(jobs)

        stats.final_count = len(jobs)

        logger.info(
            f"Deduplication complete: "
            f"{stats.initial_count} -> {stats.final_count} jobs "
            f"(exact: -{stats.exact_removed}, "
            f"fuzzy: -{stats.fuzzy_removed}, "
            f"merged: {stats.merged})"
        )

        return jobs, stats

    # ------------------------------------------------------------------
    # Utility: group duplicates
    # ------------------------------------------------------------------

    def get_duplicate_groups(self, jobs: List[Job]) -> List[List[Job]]:
        """
        Group jobs that are duplicates or near-duplicates of each other.

        Useful for inspection / reporting.

        Args:
            jobs: List of Job objects

        Returns:
            List of groups; each group is a list of duplicate/similar jobs.
            Only groups with more than one member are returned.
        """
        groups: List[List[Job]] = []
        used: Set[int] = set()

        for i, job in enumerate(jobs):
            if i in used:
                continue

            group = [job]
            used.add(i)

            for j in range(i + 1, len(jobs)):
                if j in used:
                    continue
                if self.are_exact_duplicates(job, jobs[j]) or self.are_fuzzy_duplicates(
                    job, jobs[j]
                ):
                    group.append(jobs[j])
                    used.add(j)

            if len(group) > 1:
                groups.append(group)

        logger.debug(f"Found {len(groups)} duplicate groups in {len(jobs)} jobs")
        return groups

    # ------------------------------------------------------------------
    # Cross-source deduplication helper
    # ------------------------------------------------------------------

    def deduplicate_across_sources(
        self,
        source_jobs: Dict[str, List[Job]],
        merge_sources: bool = True,
    ) -> Tuple[List[Job], DeduplicationStats]:
        """
        Deduplicate jobs collected from multiple sources.

        Args:
            source_jobs: Dictionary mapping source name → list of Job objects
            merge_sources: Whether to merge source attribution (default True)

        Returns:
            Tuple of (deduplicated_jobs, DeduplicationStats)
        """
        # Combine all jobs
        all_jobs: List[Job] = []
        for source, jobs in source_jobs.items():
            logger.info(f"Adding {len(jobs)} jobs from {source}")
            all_jobs.extend(jobs)

        logger.info(f"Total jobs before cross-source deduplication: {len(all_jobs)}")

        return self.deduplicate(all_jobs, remove_fuzzy=not merge_sources, merge_sources=merge_sources)
