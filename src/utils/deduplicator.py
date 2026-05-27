"""
Deduplication utilities for removing duplicate job listings.
Supports exact matching and fuzzy matching based on similarity.
"""

from typing import List, Set, Tuple
from difflib import SequenceMatcher
from src.models.job import Job
from src.logger import setup_logger

logger = setup_logger(__name__)


class Deduplicator:
    """Utilities for identifying and removing duplicate jobs."""
    
    @staticmethod
    def _similarity(a: str, b: str) -> float:
        """
        Calculate similarity between two strings.
        
        Args:
            a: First string
            b: Second string
            
        Returns:
            Similarity score between 0 and 1
        """
        return SequenceMatcher(None, a.lower(), b.lower()).ratio()
    
    @staticmethod
    def are_exact_duplicates(job1: Job, job2: Job) -> bool:
        """
        Check if two jobs are exact duplicates.
        Based on application link comparison.
        
        Args:
            job1: First job
            job2: Second job
            
        Returns:
            True if jobs are exact duplicates
        """
        return job1.application_link.lower() == job2.application_link.lower()
    
    @staticmethod
    def are_similar(job1: Job, job2: Job, threshold: float = 0.85) -> bool:
        """
        Check if two jobs are similar using fuzzy matching.
        Considers company, title, and location.
        
        Args:
            job1: First job
            job2: Second job
            threshold: Similarity threshold (0-1)
            
        Returns:
            True if jobs are similar
        """
        # Calculate similarity scores
        title_similarity = Deduplicator._similarity(job1.title, job2.title)
        company_similarity = Deduplicator._similarity(job1.company, job2.company)
        
        # Both company and title should be similar
        if company_similarity > threshold and title_similarity > threshold:
            return True
        
        return False
    
    @staticmethod
    def remove_exact_duplicates(jobs: List[Job]) -> Tuple[List[Job], int]:
        """
        Remove exact duplicate jobs based on application link.
        
        Args:
            jobs: List of jobs
            
        Returns:
            Tuple of (deduplicated_jobs, duplicates_removed_count)
        """
        seen_urls: Set[str] = set()
        unique_jobs: List[Job] = []
        duplicates_count = 0
        
        for job in jobs:
            url = job.application_link.lower()
            if url not in seen_urls:
                seen_urls.add(url)
                unique_jobs.append(job)
            else:
                duplicates_count += 1
                logger.debug(f"Removed exact duplicate: {job.title} from {job.company}")
        
        return unique_jobs, duplicates_count
    
    @staticmethod
    def remove_similar_duplicates(jobs: List[Job], threshold: float = 0.85) -> Tuple[List[Job], int]:
        """
        Remove similar jobs using fuzzy matching.
        Keeps the first occurrence and removes subsequent similar jobs.
        
        Args:
            jobs: List of jobs
            threshold: Similarity threshold (0-1)
            
        Returns:
            Tuple of (deduplicated_jobs, duplicates_removed_count)
        """
        unique_jobs: List[Job] = []
        duplicates_count = 0
        
        for job in jobs:
            is_duplicate = False
            
            for existing_job in unique_jobs:
                if Deduplicator.are_similar(job, existing_job, threshold):
                    is_duplicate = True
                    duplicates_count += 1
                    logger.debug(
                        f"Removed similar duplicate: {job.title} from {job.company} "
                        f"(matches {existing_job.title} from {existing_job.company})"
                    )
                    break
            
            if not is_duplicate:
                unique_jobs.append(job)
        
        return unique_jobs, duplicates_count
    
    @staticmethod
    def deduplicate(jobs: List[Job], remove_similar: bool = True, 
                   similarity_threshold: float = 0.85) -> Tuple[List[Job], dict]:
        """
        Deduplicate jobs using both exact and optional fuzzy matching.
        
        Args:
            jobs: List of jobs to deduplicate
            remove_similar: Whether to also remove similar duplicates
            similarity_threshold: Threshold for similarity matching (0-1)
            
        Returns:
            Tuple of (deduplicated_jobs, statistics_dict)
        """
        initial_count = len(jobs)
        stats = {
            'initial_count': initial_count,
            'exact_duplicates_removed': 0,
            'similar_duplicates_removed': 0,
            'final_count': initial_count,
        }
        
        # First pass: remove exact duplicates
        jobs, exact_removed = Deduplicator.remove_exact_duplicates(jobs)
        stats['exact_duplicates_removed'] = exact_removed
        
        # Second pass: remove similar duplicates if requested
        if remove_similar:
            jobs, similar_removed = Deduplicator.remove_similar_duplicates(
                jobs, 
                similarity_threshold
            )
            stats['similar_duplicates_removed'] = similar_removed
        
        stats['final_count'] = len(jobs)
        
        logger.info(
            f"Deduplication complete: "
            f"{stats['initial_count']} → {stats['final_count']} jobs "
            f"(Exact: {stats['exact_duplicates_removed']}, "
            f"Similar: {stats['similar_duplicates_removed']})"
        )
        
        return jobs, stats
    
    @staticmethod
    def get_duplicate_groups(jobs: List[Job], threshold: float = 0.85) -> List[List[Job]]:
        """
        Group duplicate/similar jobs together.
        
        Args:
            jobs: List of jobs
            threshold: Similarity threshold (0-1)
            
        Returns:
            List of job groups (each group contains duplicates/similar jobs)
        """
        groups: List[List[Job]] = []
        used_indices: Set[int] = set()
        
        for i, job in enumerate(jobs):
            if i in used_indices:
                continue
            
            group = [job]
            used_indices.add(i)
            
            for j in range(i + 1, len(jobs)):
                if j in used_indices:
                    continue
                
                if (Deduplicator.are_exact_duplicates(job, jobs[j]) or 
                    Deduplicator.are_similar(job, jobs[j], threshold)):
                    group.append(jobs[j])
                    used_indices.add(j)
            
            if len(group) > 1 or group[0].application_link in [j.application_link for k in groups for j in k]:
                groups.append(group)
        
        return groups
