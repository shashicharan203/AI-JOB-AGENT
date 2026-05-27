"""
Unit tests for Deduplicator utility.
"""

import pytest
from src.models.job import Job
from src.utils.deduplicator import Deduplicator


class TestSimilarityCalculation:
    """Test string similarity calculation."""
    
    def test_similarity_identical_strings(self):
        """Test similarity of identical strings."""
        similarity = Deduplicator._similarity("Software Engineer", "Software Engineer")
        
        assert similarity == 1.0
    
    def test_similarity_different_strings(self):
        """Test similarity of different strings."""
        similarity = Deduplicator._similarity("Software Engineer", "Data Scientist")
        
        assert similarity < 0.5
    
    def test_similarity_case_insensitive(self):
        """Test that similarity is case insensitive."""
        similarity1 = Deduplicator._similarity("Software Engineer", "software engineer")
        similarity2 = Deduplicator._similarity("PYTHON", "python")
        
        assert similarity1 == 1.0
        assert similarity2 == 1.0


class TestExactDuplicateDetection:
    """Test exact duplicate detection."""
    
    @pytest.fixture
    def sample_job(self):
        """Create a sample job."""
        return Job(
            title="Software Engineer",
            company="Tech Corp",
            location="Bangalore",
            job_type="Full-time",
            salary_range="10-15 LPA",
            description="Build great software",
            application_link="https://example.com/jobs/123",
            source="Naukri"
        )
    
    def test_exact_duplicate_same_link(self, sample_job):
        """Test detecting exact duplicate by same link."""
        job_duplicate = Job(
            title="Software Engineer",
            company="Tech Corp",
            location="Bangalore",
            job_type="Full-time",
            salary_range="15-20 LPA",  # Different salary
            description="Build great software",
            application_link="https://example.com/jobs/123",  # Same link
            source="RemoteOK"  # Different source
        )
        
        assert Deduplicator.are_exact_duplicates(sample_job, job_duplicate)
    
    def test_exact_duplicate_different_link(self, sample_job):
        """Test that different links are not exact duplicates."""
        job_different = Job(
            title="Software Engineer",
            company="Tech Corp",
            location="Bangalore",
            job_type="Full-time",
            salary_range="10-15 LPA",
            description="Build great software",
            application_link="https://example.com/jobs/456",  # Different link
            source="Naukri"
        )
        
        assert not Deduplicator.are_exact_duplicates(sample_job, job_different)
    
    def test_exact_duplicate_case_insensitive_urls(self):
        """Test that URL comparison is case insensitive."""
        job1 = Job(
            title="Software Engineer",
            company="Tech Corp",
            location="Bangalore",
            job_type="Full-time",
            salary_range="10-15 LPA",
            description="Build great software",
            application_link="https://example.com/jobs/123",
            source="Naukri"
        )
        
        job2 = Job(
            title="Software Engineer",
            company="Tech Corp",
            location="Bangalore",
            job_type="Full-time",
            salary_range="10-15 LPA",
            description="Build great software",
            application_link="https://example.com/jobs/123".upper(),
            source="Naukri"
        )
        
        assert Deduplicator.are_exact_duplicates(job1, job2)


class TestSimilarDuplicateDetection:
    """Test similar duplicate detection using fuzzy matching."""
    
    def test_similar_jobs_same_company_title(self):
        """Test detecting similar jobs with same company and title."""
        job1 = Job(
            title="Software Engineer",
            company="Tech Corp",
            location="Bangalore",
            job_type="Full-time",
            salary_range="10-15 LPA",
            description="Build great software",
            application_link="https://example.com/jobs/123",
            source="Naukri"
        )
        
        job2 = Job(
            title="Software Engineer",
            company="Tech Corp",
            location="Mumbai",
            job_type="Full-time",
            salary_range="15-20 LPA",
            description="Different description",
            application_link="https://example.com/jobs/456",
            source="RemoteOK"
        )
        
        assert Deduplicator.are_similar(job1, job2, threshold=0.85)
    
    def test_different_jobs_not_similar(self):
        """Test that different jobs are not similar."""
        job1 = Job(
            title="Software Engineer",
            company="Tech Corp",
            location="Bangalore",
            job_type="Full-time",
            salary_range="10-15 LPA",
            description="Build great software",
            application_link="https://example.com/jobs/123",
            source="Naukri"
        )
        
        job2 = Job(
            title="Data Scientist",
            company="AI Labs",
            location="Mumbai",
            job_type="Full-time",
            salary_range="15-20 LPA",
            description="Different description",
            application_link="https://example.com/jobs/456",
            source="RemoteOK"
        )
        
        assert not Deduplicator.are_similar(job1, job2, threshold=0.85)


class TestRemoveExactDuplicates:
    """Test removing exact duplicate jobs."""
    
    def test_remove_exact_duplicates_single(self):
        """Test removing a single exact duplicate."""
        jobs = [
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="https://example.com/jobs/123",
                source="Naukri"
            ),
            Job(
                title="Senior Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="20-25 LPA",
                description="Senior role",
                application_link="https://example.com/jobs/123",  # Same link
                source="RemoteOK"
            ),
        ]
        
        unique, duplicates_count = Deduplicator.remove_exact_duplicates(jobs)
        
        assert len(unique) == 1
        assert duplicates_count == 1
    
    def test_remove_exact_duplicates_multiple(self):
        """Test removing multiple exact duplicates."""
        jobs = [
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="https://example.com/jobs/123",
                source="Naukri"
            ),
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="https://example.com/jobs/123",
                source="Naukri"
            ),
            Job(
                title="Data Scientist",
                company="AI Labs",
                location="Mumbai",
                job_type="Full-time",
                salary_range="15-20 LPA",
                description="Work with ML",
                application_link="https://example.com/jobs/456",
                source="RemoteOK"
            ),
        ]
        
        unique, duplicates_count = Deduplicator.remove_exact_duplicates(jobs)
        
        assert len(unique) == 2
        assert duplicates_count == 1
    
    def test_remove_exact_duplicates_no_duplicates(self):
        """Test when there are no duplicates."""
        jobs = [
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="https://example.com/jobs/123",
                source="Naukri"
            ),
            Job(
                title="Data Scientist",
                company="AI Labs",
                location="Mumbai",
                job_type="Full-time",
                salary_range="15-20 LPA",
                description="Work with ML",
                application_link="https://example.com/jobs/456",
                source="RemoteOK"
            ),
        ]
        
        unique, duplicates_count = Deduplicator.remove_exact_duplicates(jobs)
        
        assert len(unique) == 2
        assert duplicates_count == 0


class TestRemoveSimilarDuplicates:
    """Test removing similar duplicate jobs."""
    
    def test_remove_similar_duplicates(self):
        """Test removing similar duplicates."""
        jobs = [
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="https://example.com/jobs/123",
                source="Naukri"
            ),
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Mumbai",
                job_type="Full-time",
                salary_range="15-20 LPA",
                description="Different location",
                application_link="https://example.com/jobs/456",
                source="RemoteOK"
            ),
        ]
        
        unique, duplicates_count = Deduplicator.remove_similar_duplicates(
            jobs, 
            threshold=0.85
        )
        
        assert len(unique) == 1
        assert duplicates_count == 1


class TestCompleteDeduplication:
    """Test complete deduplication pipeline."""
    
    def test_deduplicate_mixed(self):
        """Test deduplicating with both exact and similar duplicates."""
        jobs = [
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="https://example.com/jobs/123",
                source="Naukri"
            ),
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="https://example.com/jobs/123",  # Exact duplicate
                source="RemoteOK"
            ),
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Mumbai",
                job_type="Full-time",
                salary_range="15-20 LPA",
                description="Different location",
                application_link="https://example.com/jobs/456",  # Similar
                source="WellFound"
            ),
        ]
        
        unique, stats = Deduplicator.deduplicate(jobs, remove_similar=True)
        
        assert stats["initial_count"] == 3
        assert stats["exact_duplicates_removed"] >= 1
        assert len(unique) <= 2
