"""
Unit tests for JobDeduplicator (Phase 3 processor version).
"""

import pytest
from src.processors.deduplicator import JobDeduplicator, DeduplicationStats
from src.models.job import Job


@pytest.fixture
def base_job():
    return Job(
        title="Software Engineer",
        company="Tech Corp",
        location="Bangalore",
        job_type="Full-time",
        salary_range="10 LPA",
        description="Build great software",
        application_link="https://example.com/jobs/123",
        source="Naukri",
    )


class TestJobDeduplicatorInit:
    """Tests for initialisation."""

    def test_default_threshold(self):
        dedup = JobDeduplicator()
        assert 0.0 < dedup.similarity_threshold <= 1.0

    def test_custom_threshold(self):
        dedup = JobDeduplicator(similarity_threshold=0.9)
        assert dedup.similarity_threshold == 0.9


class TestExactDuplicateDetection:
    """Tests for are_exact_duplicates."""

    def test_same_url(self, base_job):
        dup = Job(
            title="Senior Engineer", company="Tech Corp",
            location="Mumbai", job_type="Full-time", salary_range="20 LPA",
            description="Senior role",
            application_link="https://example.com/jobs/123",
            source="RemoteOK",
        )
        dedup = JobDeduplicator()
        assert dedup.are_exact_duplicates(base_job, dup) is True

    def test_different_url(self, base_job):
        other = Job(
            title="Software Engineer", company="Tech Corp",
            location="Bangalore", job_type="Full-time", salary_range="10 LPA",
            description="Build great software",
            application_link="https://example.com/jobs/456",
            source="Naukri",
        )
        dedup = JobDeduplicator()
        assert dedup.are_exact_duplicates(base_job, other) is False


class TestFuzzyDuplicateDetection:
    """Tests for are_fuzzy_duplicates."""

    def test_same_company_title(self, base_job):
        similar = Job(
            title="Software Engineer", company="Tech Corp",
            location="Mumbai", job_type="Full-time", salary_range="15 LPA",
            description="Different location",
            application_link="https://example.com/jobs/456",
            source="RemoteOK",
        )
        dedup = JobDeduplicator(similarity_threshold=0.8)
        assert dedup.are_fuzzy_duplicates(base_job, similar) is True

    def test_different_company(self, base_job):
        other = Job(
            title="Data Scientist", company="AI Labs",
            location="Mumbai", job_type="Full-time", salary_range="15 LPA",
            description="ML role",
            application_link="https://example.com/jobs/789",
            source="RemoteOK",
        )
        dedup = JobDeduplicator(similarity_threshold=0.8)
        assert dedup.are_fuzzy_duplicates(base_job, other) is False


class TestRemoveExactDuplicates:
    """Tests for remove_exact_duplicates."""

    def test_removes_duplicate(self, base_job):
        dup = Job(
            title="Duplicate", company="Other",
            location="Remote", job_type="Full-time", salary_range="5 LPA",
            description="desc",
            application_link="https://example.com/jobs/123",
            source="WellFound",
        )
        dedup = JobDeduplicator()
        result, count = dedup.remove_exact_duplicates([base_job, dup])
        assert len(result) == 1
        assert count == 1

    def test_no_duplicates(self, base_job):
        other = Job(
            title="Data Sci", company="AI Labs",
            location="Remote", job_type="Full-time", salary_range="15 LPA",
            description="ML role",
            application_link="https://example.com/jobs/456",
            source="RemoteOK",
        )
        dedup = JobDeduplicator()
        result, count = dedup.remove_exact_duplicates([base_job, other])
        assert len(result) == 2
        assert count == 0


class TestRemoveFuzzyDuplicates:
    """Tests for remove_fuzzy_duplicates."""

    def test_removes_similar(self, base_job):
        similar = Job(
            title="Software Engineer", company="Tech Corp",
            location="Mumbai", job_type="Full-time", salary_range="15 LPA",
            description="Different location",
            application_link="https://example.com/jobs/456",
            source="RemoteOK",
        )
        dedup = JobDeduplicator(similarity_threshold=0.8)
        result, count = dedup.remove_fuzzy_duplicates([base_job, similar])
        assert len(result) == 1
        assert count == 1

    def test_keeps_different(self, base_job):
        other = Job(
            title="Data Sci", company="AI Labs",
            location="Remote", job_type="Full-time", salary_range="15 LPA",
            description="ML role",
            application_link="https://example.com/jobs/456",
            source="RemoteOK",
        )
        dedup = JobDeduplicator(similarity_threshold=0.8)
        result, count = dedup.remove_fuzzy_duplicates([base_job, other])
        assert len(result) == 2
        assert count == 0


class TestMergeSources:
    """Tests for merge_sources."""

    def test_merges_source(self, base_job):
        same_job_other_source = Job(
            title="Software Engineer", company="Tech Corp",
            location="Bangalore", job_type="Full-time", salary_range="10 LPA",
            description="Build great software",
            application_link="https://example.com/jobs/456",
            source="RemoteOK",
        )
        dedup = JobDeduplicator(similarity_threshold=0.8)
        result, merges = dedup.merge_sources([base_job, same_job_other_source])
        assert len(result) == 1
        assert merges == 1
        assert "," in result[0].source

    def test_no_merge_different_jobs(self, base_job):
        other = Job(
            title="Data Sci", company="AI Labs",
            location="Remote", job_type="Full-time", salary_range="15 LPA",
            description="ML role",
            application_link="https://example.com/jobs/456",
            source="RemoteOK",
        )
        dedup = JobDeduplicator(similarity_threshold=0.8)
        result, merges = dedup.merge_sources([base_job, other])
        assert len(result) == 2
        assert merges == 0


class TestFullDeduplicate:
    """Tests for the full deduplicate pipeline."""

    def test_empty_list(self):
        dedup = JobDeduplicator()
        result, stats = dedup.deduplicate([])
        assert len(result) == 0
        assert stats.initial_count == 0

    def test_deduplicate_with_fuzzy(self, base_job):
        jobs = [
            base_job,
            Job(
                title="Software Engineer", company="Tech Corp",
                location="Bangalore", job_type="Full-time", salary_range="10 LPA",
                description="desc",
                application_link="https://example.com/jobs/123",
                source="RemoteOK",
            ),  # exact dup
            Job(
                title="Software Engineer", company="Tech Corp",
                location="Mumbai", job_type="Full-time", salary_range="15 LPA",
                description="Different loc",
                application_link="https://example.com/jobs/456",
                source="WellFound",
            ),  # fuzzy dup
        ]
        dedup = JobDeduplicator(similarity_threshold=0.8)
        result, stats = dedup.deduplicate(jobs, remove_fuzzy=True, merge_sources=False)
        assert stats.initial_count == 3
        assert stats.final_count <= 2
        assert stats.exact_removed >= 1

    def test_deduplicate_with_merge(self, base_job):
        jobs = [
            base_job,
            Job(
                title="Software Engineer", company="Tech Corp",
                location="Mumbai", job_type="Full-time", salary_range="15 LPA",
                description="Different loc",
                application_link="https://example.com/jobs/456",
                source="RemoteOK",
            ),
        ]
        dedup = JobDeduplicator(similarity_threshold=0.8)
        result, stats = dedup.deduplicate(jobs, remove_fuzzy=False, merge_sources=True)
        assert stats.initial_count == 2
        assert stats.final_count == 1
        assert stats.merged >= 1

    def test_deduplicate_stats(self, base_job):
        dedup = JobDeduplicator()
        _, stats = dedup.deduplicate([base_job])
        assert isinstance(stats, DeduplicationStats)
        assert isinstance(stats.to_dict(), dict)


class TestDeduplicationStats:
    """Tests for DeduplicationStats."""

    def test_defaults(self):
        s = DeduplicationStats(initial_count=10)
        assert s.initial_count == 10
        assert s.final_count == 10
        assert s.total_removed == 0

    def test_total_removed(self):
        s = DeduplicationStats(5)
        s.exact_removed = 2
        s.fuzzy_removed = 1
        assert s.total_removed == 3

    def test_to_dict(self):
        s = DeduplicationStats(10)
        d = s.to_dict()
        assert d["initial_count"] == 10
        assert "final_count" in d
        assert "exact_duplicates_removed" in d


class TestGetDuplicateGroups:
    """Tests for get_duplicate_groups."""

    def test_finds_groups(self, base_job):
        dup = Job(
            title="Software Engineer", company="Tech Corp",
            location="Mumbai", job_type="Full-time", salary_range="15 LPA",
            description="desc",
            application_link="https://example.com/jobs/456",
            source="RemoteOK",
        )
        different = Job(
            title="Data Scientist", company="AI Labs",
            location="Remote", job_type="Full-time", salary_range="20 LPA",
            description="ML role",
            application_link="https://example.com/jobs/789",
            source="WellFound",
        )
        dedup = JobDeduplicator(similarity_threshold=0.8)
        groups = dedup.get_duplicate_groups([base_job, dup, different])
        assert len(groups) == 1
        assert len(groups[0]) == 2


class TestDeduplicateAcrossSources:
    """Tests for deduplicate_across_sources."""

    def test_combines_and_dedup(self, base_job):
        source_jobs = {
            "Naukri": [base_job],
            "RemoteOK": [
                Job(
                    title="Software Engineer", company="Tech Corp",
                    location="Bangalore", job_type="Full-time",
                    salary_range="10 LPA", description="desc",
                    application_link="https://example.com/jobs/456",
                    source="RemoteOK",
                ),
            ],
        }
        dedup = JobDeduplicator(similarity_threshold=0.8)
        result, stats = dedup.deduplicate_across_sources(
            source_jobs, merge_sources=True
        )
        assert stats.initial_count == 2
        assert stats.final_count == 1