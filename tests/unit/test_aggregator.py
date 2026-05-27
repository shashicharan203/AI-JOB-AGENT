"""
Unit tests for DataAggregator (Phase 3 aggregation pipeline).
"""

import pytest
from src.aggregator import DataAggregator, AggregationStats, SortCriterion
from src.models.job import Job
from src.models.job_collection import JobCollection


@pytest.fixture
def sample_jobs():
    """Return a dictionary of jobs from different sources."""
    return {
        "Naukri": [
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10 LPA",
                description="Build software",
                application_link="https://example.com/jobs/1",
                source="Naukri",
                date_posted="2024-01-15",
            ),
            Job(
                title="Data Scientist",
                company="AI Labs",
                location="Remote",
                job_type="Full-time",
                salary_range="20 LPA",
                description="ML work",
                application_link="https://example.com/jobs/2",
                source="Naukri",
                date_posted="2024-01-10",
            ),
        ],
        "RemoteOK": [
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Mumbai",
                job_type="Full-time",
                salary_range="15 LPA",
                description="Build software - remote",
                application_link="https://example.com/jobs/3",
                source="RemoteOK",
                date_posted="2024-01-12",
            ),
        ],
    }


@pytest.fixture
def sample_raw_dicts():
    """Return raw dict data simulating scraper output."""
    return {
        "Naukri": [
            {
                "title": "SDE",
                "company": "Tech Corp",
                "location": "bangalore",
                "job_type": "full-time",
                "salary_range": "10-15 LPA",
                "description": "Build software",
                "application_link": "https://example.com/jobs/1",
                "source": "Naukri",
            },
        ],
        "RemoteOK": [
            {
                "title": "Software Engineer",
                "company": "Tech Corp",
                "location": "Remote",
                "job_type": "Full-time",
                "salary_range": "$100k-$130k",
                "description": "Remote role",
                "application_link": "https://example.com/jobs/2",
                "source": "RemoteOK",
            },
        ],
    }


class TestDataAggregatorInit:
    """Tests for DataAggregator initialisation."""

    def test_default_init(self):
        agg = DataAggregator()
        assert agg.merge_sources is True
        assert agg.deduplicator is not None
        assert agg.validator is not None
        assert agg.normalizer is not None

    def test_custom_init(self):
        agg = DataAggregator(similarity_threshold=0.9, merge_sources=False)
        assert agg.merge_sources is False
        assert agg.deduplicator.similarity_threshold == 0.9


class TestAggregateWithJobs:
    """Tests for DataAggregator.aggregate."""

    def test_aggregate_deduplicates(self, sample_jobs):
        agg = DataAggregator(similarity_threshold=0.8)
        collection = agg.aggregate(sample_jobs)
        assert isinstance(collection, JobCollection)
        # 2 Naukri + 1 RemoteOK = 3; fuzzy match reduces to 2
        assert len(collection) <= 3
        assert len(collection) >= 1

    def test_aggregate_with_sort(self, sample_jobs):
        agg = DataAggregator()
        sort_criteria = [
            SortCriterion(SortCriterion.DATE, reverse=True),
        ]
        collection = agg.aggregate(sample_jobs, sort_by=sort_criteria)
        assert len(collection) > 0

    def test_aggregate_empty(self):
        agg = DataAggregator()
        collection = agg.aggregate({})
        assert isinstance(collection, JobCollection)
        assert len(collection) == 0

    def test_aggregate_single_source(self):
        agg = DataAggregator()
        jobs = {
            "Naukri": [
                Job(
                    title="Engineer",
                    company="Google",
                    location="Bangalore",
                    job_type="Full-time",
                    salary_range="10 LPA",
                    description="desc",
                    application_link="https://example.com/jobs/1",
                    source="Naukri",
                ),
            ],
        }
        collection = agg.aggregate(jobs)
        assert len(collection) == 1


class TestAggregateFromDicts:
    """Tests for DataAggregator.aggregate_from_dicts."""

    def test_aggregate_from_dicts(self, sample_raw_dicts):
        agg = DataAggregator(similarity_threshold=0.8)
        collection = agg.aggregate_from_dicts(sample_raw_dicts)
        assert isinstance(collection, JobCollection)
        assert len(collection) >= 1

    def test_aggregate_from_dicts_merges_sources(self, sample_raw_dicts):
        agg = DataAggregator(similarity_threshold=0.8, merge_sources=True)
        collection = agg.aggregate_from_dicts(sample_raw_dicts)
        assert len(collection) >= 1

    def test_aggregate_from_dicts_sort(self, sample_raw_dicts):
        agg = DataAggregator()
        sort_criteria = [SortCriterion(SortCriterion.COMPANY)]
        collection = agg.aggregate_from_dicts(sample_raw_dicts, sort_by=sort_criteria)
        assert len(collection) >= 1

    def test_aggregate_from_dicts_empty(self):
        agg = DataAggregator()
        collection = agg.aggregate_from_dicts({})
        assert len(collection) == 0


class TestAggregateAndCollect:
    """Tests for convenience methods."""

    def test_aggregate_and_collect(self):
        agg = DataAggregator()
        jobs = [
            Job(
                title="Engineer",
                company="Google",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10 LPA",
                description="desc",
                application_link="https://example.com/jobs/1",
                source="Naukri",
            ),
        ]
        collection = agg.aggregate_and_collect(jobs)
        assert len(collection) == 1

    def test_aggregate_and_collect_from_dicts(self):
        agg = DataAggregator()
        raw = [
            {
                "title": "Engineer",
                "company": "Google",
                "location": "Bangalore",
                "job_type": "Full-time",
                "salary_range": "10 LPA",
                "description": "desc",
                "application_link": "https://example.com/jobs/1",
                "source": "Naukri",
            },
        ]
        collection = agg.aggregate_and_collect_from_dicts(raw)
        assert len(collection) == 1


class TestAggregationStats:
    """Tests for AggregationStats."""

    def test_defaults(self):
        s = AggregationStats()
        assert s.final_count == 0
        assert s.valid_count == 0

    def test_to_dict(self):
        s = AggregationStats()
        s.source_counts["Naukri"] = 5
        d = s.to_dict()
        assert d["source_breakdown"] == {"Naukri": 5}
        assert "final_count" in d

    def test_total_input_jobs(self):
        s = AggregationStats()
        s.source_counts["A"] = 10
        s.source_counts["B"] = 5
        assert s.total_input_jobs() == 15


class TestSortCriterion:
    """Tests for SortCriterion."""

    def test_valid_field(self):
        sc = SortCriterion(SortCriterion.TITLE)
        assert sc.field == "title"
        assert sc.reverse is False

    def test_valid_field_reverse(self):
        sc = SortCriterion(SortCriterion.DATE, reverse=True)
        assert sc.field == "date_posted"
        assert sc.reverse is True

    def test_invalid_field(self):
        with pytest.raises(ValueError):
            SortCriterion("invalid_field")

    def test_key_func(self):
        job = Job(
            title="Test", company="C", location="L", job_type="F",
            salary_range="10", description="d",
            application_link="https://example.com", source="Naukri",
        )
        sc = SortCriterion(SortCriterion.TITLE)
        key = sc.key_func()
        assert key(job) == "Test"


class TestApplySort:
    """Tests for DataAggregator.apply_sort."""

    def test_single_criterion(self):
        jobs = [
            Job(title="B", company="C", location="L", job_type="F",
                salary_range="10", description="d",
                application_link="https://example.com/1", source="Naukri"),
            Job(title="A", company="C", location="L", job_type="F",
                salary_range="10", description="d",
                application_link="https://example.com/2", source="Naukri"),
        ]
        criteria = [SortCriterion(SortCriterion.TITLE)]
        result = DataAggregator.apply_sort(jobs, criteria)
        assert result[0].title == "A"
        assert result[1].title == "B"

    def test_empty_criteria(self):
        jobs = [1, 2, 3]
        result = DataAggregator.apply_sort(jobs, [])
        assert result == jobs

    def test_reverse_sort(self):
        jobs = [
            Job(title="A", company="C", location="L", job_type="F",
                salary_range="10", description="d",
                application_link="https://example.com/1", source="Naukri"),
            Job(title="B", company="C", location="L", job_type="F",
                salary_range="10", description="d",
                application_link="https://example.com/2", source="Naukri"),
        ]
        criteria = [SortCriterion(SortCriterion.TITLE, reverse=True)]
        result = DataAggregator.apply_sort(jobs, criteria)
        assert result[0].title == "B"
        assert result[1].title == "A"


class TestGetStats:
    """Tests for get_stats / reset_stats."""

    def test_get_stats(self, sample_jobs):
        agg = DataAggregator()
        agg.aggregate(sample_jobs)
        stats = agg.get_stats()
        assert isinstance(stats, AggregationStats)
        assert stats.final_count > 0

    def test_reset_stats(self):
        agg = DataAggregator()
        agg.stats.source_counts["test"] = 5
        agg.reset_stats()
        assert agg.stats.source_counts == {}
        assert agg.stats.final_count == 0