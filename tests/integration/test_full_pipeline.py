"""
Integration tests for the full job agent pipeline with mock data.
Tests the complete flow: scrapers -> data processing -> export -> report.
"""

import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.models.job import Job
from src.models.job_collection import JobCollection
from src.aggregator import DataAggregator, SortCriterion
from src.exporters.csv_exporter import CSVExporter
from src.exporters.report_generator import ReportGenerator
from src.validators.job_validator import JobValidator


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_naukri_jobs():
    """Simulate raw job data from Naukri scraper."""
    return [
        Job(
            title="Senior Software Engineer",
            company="Tech Corp",
            location="Bangalore",
            job_type="Full-time",
            salary_range="15-20 LPA",
            description="Build and maintain core platform services",
            application_link="https://naukri.com/job/001",
            source="Naukri",
            date_posted="3 days ago",
        ),
        Job(
            title="Data Scientist",
            company="AI Labs",
            location="Remote",
            job_type="Full-time",
            salary_range="20-25 LPA",
            description="Develop ML models for recommendation engine",
            application_link="https://naukri.com/job/002",
            source="Naukri",
            date_posted="1 day ago",
        ),
    ]


@pytest.fixture
def mock_remoteok_jobs():
    """Simulate raw job data from RemoteOK scraper."""
    return [
        Job(
            title="Senior Software Engineer",
            company="Tech Corp",
            location="Remote",
            job_type="Full-time",
            salary_range="$120k-$150k",
            description="Remote role - build core platform",
            application_link="https://remoteok.com/job/101",
            source="RemoteOK",
            date_posted="2 days ago",
        ),
        Job(
            title="Frontend Developer",
            company="Web Studio",
            location="Remote",
            job_type="Contract",
            salary_range="$80k-$100k",
            description="React / TypeScript developer",
            application_link="https://remoteok.com/job/102",
            source="RemoteOK",
            date_posted="5 days ago",
        ),
    ]


@pytest.fixture
def mock_wellfound_jobs():
    """Simulate raw job data from WellFound scraper."""
    return [
        Job(
            title="Senior Software Engineer",
            company="Tech Corp",
            location="San Francisco",
            job_type="Full-time",
            salary_range="$150k-$180k",
            description="Join our growing engineering team",
            application_link="https://wellfound.com/job/201",
            source="WellFound",
            date_posted="1 week ago",
        ),
    ]


@pytest.fixture
def source_jobs(mock_naukri_jobs, mock_remoteok_jobs, mock_wellfound_jobs):
    """Combine all source jobs into a dict."""
    return {
        "Naukri": mock_naukri_jobs,
        "RemoteOK": mock_remoteok_jobs,
        "WellFound": mock_wellfound_jobs,
    }


@pytest.fixture
def sample_raw_dicts():
    """Simulate raw dict output from scrapers before Job creation."""
    return {
        "Naukri": [
            {
                "title": "SDE1",
                "company": "Google",
                "location": "bangalore",
                "job_type": "full-time",
                "salary_range": "20-30 LPA",
                "description": "Build next-gen products",
                "application_link": "https://naukri.com/job/301",
                "source": "Naukri",
                "date_posted": "today",
            },
        ],
        "RemoteOK": [
            {
                "title": "Software Development Engineer I",
                "company": "Google",
                "location": "Remote",
                "job_type": "Full-time",
                "salary_range": "$100k-$130k",
                "description": "Remote - build next-gen products",
                "application_link": "https://remoteok.com/job/302",
                "source": "RemoteOK",
                "date_posted": "yesterday",
            },
        ],
    }


@pytest.fixture
def temp_output(tmp_path):
    """Create a temporary output directory."""
    return tmp_path / "output"


# ---------------------------------------------------------------------------
# Integration: Aggregation Pipeline
# ---------------------------------------------------------------------------

class TestAggregationPipeline:
    """Test the full aggregation pipeline with cross-source data."""

    def test_aggregate_from_multiple_sources(self, source_jobs):
        """Aggregate jobs from all three sources."""
        aggregator = DataAggregator(similarity_threshold=0.8)
        collection = aggregator.aggregate(source_jobs)

        # Should have 5 raw jobs, some merge via fuzzy dedup
        assert isinstance(collection, JobCollection)
        assert len(collection) <= 5
        assert len(collection) >= 1

        # Verify source tracking
        stats = aggregator.get_stats()
        assert stats.initial_count == 5  # 2 Naukri + 2 RemoteOK + 1 WellFound

    def test_aggregate_with_merge_sources(self, source_jobs):
        """Aggregate with source merging enabled."""
        aggregator = DataAggregator(similarity_threshold=0.8, merge_sources=True)
        collection = aggregator.aggregate(source_jobs)

        # Check if any jobs have merged source attribution
        for job in collection:
            if job.company == "Tech Corp" and "Senior Software Engineer" in job.title:
                # May have merged sources
                assert job.source is not None

    def test_aggregate_with_sorting(self, source_jobs):
        """Aggregate and sort results."""
        aggregator = DataAggregator(similarity_threshold=0.8)
        sort_criteria = [SortCriterion(SortCriterion.COMPANY)]
        collection = aggregator.aggregate(source_jobs, sort_by=sort_criteria)
        assert len(collection) > 0

    def test_aggregate_from_raw_dicts(self, sample_raw_dicts):
        """Aggregate from raw dictionaries (simulating scraper output)."""
        aggregator = DataAggregator(similarity_threshold=0.8)
        collection = aggregator.aggregate_from_dicts(sample_raw_dicts)

        # SDE1 and Software Development Engineer I should be fuzzy merged
        assert len(collection) <= 2
        assert len(collection) >= 1


# ---------------------------------------------------------------------------
# Integration: Validation Pipeline
# ---------------------------------------------------------------------------

class TestValidationIntegration:
    """Test validation across aggregated results."""

    def test_validate_aggregated_results(self, source_jobs):
        """Validate that aggregated jobs pass validation."""
        aggregator = DataAggregator()
        collection = aggregator.aggregate(source_jobs)

        valid, invalid = JobValidator.filter_valid_jobs(collection.jobs)
        assert len(invalid) == 0

    def test_filter_invalid_jobs(self):
        """Ensure invalid jobs are filtered out during aggregation."""
        # Use aggregate_from_dicts with bad data - the aggregator handles
        # invalid dicts gracefully during Job construction
        bad_dicts = {
            "BadSource": [
                {
                    "title": "",
                    "company": "",
                    "location": "L",
                    "job_type": "F",
                    "salary_range": "10",
                    "description": "d",
                    "application_link": "https://ex.com/bad",
                    "source": "Naukri",
                },
            ],
        }
        aggregator = DataAggregator()
        collection = aggregator.aggregate_from_dicts(bad_dicts)
        assert len(collection) == 0


# ---------------------------------------------------------------------------
# Integration: Export Pipeline
# ---------------------------------------------------------------------------

class TestExportPipeline:
    """Test the full export pipeline."""

    def test_export_validation_results(self, source_jobs, temp_output):
        """Aggregate then export to CSV."""
        aggregator = DataAggregator(similarity_threshold=0.8)
        collection = aggregator.aggregate(source_jobs)

        # Export
        csv_path = CSVExporter.export_collection(
            collection,
            output_dir=temp_output,
            job_title="Software Engineer",
        )
        assert csv_path.exists()
        assert csv_path.suffix == ".csv"

        # Verify content
        content = csv_path.read_text(encoding="utf-8")
        assert "Job Title" in content
        assert "Senior Software Engineer" in content or "Data Scientist" in content

    def test_export_with_summary(self, source_jobs, temp_output):
        """Aggregate, export, and verify summary."""
        aggregator = DataAggregator(similarity_threshold=0.8)
        collection = aggregator.aggregate(source_jobs)

        summary = CSVExporter.export_with_summary(
            collection,
            output_dir=temp_output,
            job_title="Engineer",
        )
        assert summary["total_jobs"] > 0
        assert "csv_file" in summary
        assert "export_timestamp" in summary

    def test_export_and_report(self, source_jobs, temp_output):
        """Aggregate, export, and generate report."""
        aggregator = DataAggregator(similarity_threshold=0.8)
        collection = aggregator.aggregate(source_jobs)

        # Export
        csv_path = CSVExporter.export_collection(
            collection,
            output_dir=temp_output,
            job_title="Engineer",
        )

        # Generate report
        report = ReportGenerator.generate_report(
            collection,
            job_title="Engineer",
            export_path=str(csv_path),
        )
        assert "JOB SEARCH REPORT" in report
        assert "TOTAL" in report

    def test_append_to_csv(self, source_jobs, temp_output):
        """Append additional job results to an existing CSV."""
        aggregator = DataAggregator(similarity_threshold=0.8)
        collection = aggregator.aggregate(source_jobs)

        # First export
        csv_path = CSVExporter.export_collection(
            collection,
            output_dir=temp_output,
            job_title="Engineer",
        )

        # Append more jobs
        extra = [
            Job(
                title="DevOps Engineer", company="Cloud Co",
                location="Remote", job_type="Full-time",
                salary_range="25 LPA", description="CI/CD pipelines",
                application_link="https://example.com/devops",
                source="Naukri",
            ),
        ]
        CSVExporter.append_to_csv(extra, csv_path)

        # Verify appended
        content = csv_path.read_text(encoding="utf-8")
        assert "DevOps Engineer" in content


# ---------------------------------------------------------------------------
# Integration: End-to-End Pipeline
# ---------------------------------------------------------------------------

class TestEndToEndPipeline:
    """Complete end-to-end pipeline test with mock data."""

    def test_full_pipeline_with_all_sources(self, source_jobs, temp_output):
        """
        Simulate the full pipeline:
        1. Aggregate from sources
        2. Export to CSV
        3. Generate report
        4. Verify all files exist
        """
        # Step 1: Aggregate
        aggregator = DataAggregator(similarity_threshold=0.8)
        collection = aggregator.aggregate(source_jobs)

        assert len(collection) > 0

        # Step 2: Export
        csv_path = CSVExporter.export_collection(
            collection,
            output_dir=temp_output,
            job_title="Software Engineer",
        )
        assert csv_path.exists()

        # Step 3: Generate and save report
        report_path = ReportGenerator.save_report(
            collection,
            output_dir=temp_output,
            job_title="Software Engineer",
            export_path=str(csv_path),
        )
        assert report_path.exists()

        # Step 4: Verify report content
        report_text = report_path.read_text(encoding="utf-8")
        assert "JOB SEARCH REPORT" in report_text
        assert str(csv_path.name) in report_text

    def test_pipeline_with_empty_results(self, temp_output):
        """Test pipeline handles empty results gracefully."""
        aggregator = DataAggregator()
        collection = aggregator.aggregate({})

        # Export empty
        csv_path = CSVExporter.export_collection(collection, output_dir=temp_output)
        assert csv_path.exists()
        content = csv_path.read_text(encoding="utf-8")
        assert "Job Title" in content  # Header only

    def test_pipeline_sorting_and_filtering(self, source_jobs, temp_output):
        """Test sorting and filtering in the pipeline."""
        aggregator = DataAggregator(similarity_threshold=0.8)
        sort_criteria = [SortCriterion(SortCriterion.DATE, reverse=True)]

        collection = aggregator.aggregate(source_jobs, sort_by=sort_criteria)
        assert len(collection) > 0

        # Export sorted results
        csv_path = CSVExporter.export_collection(
            collection,
            output_dir=temp_output,
            job_title="Sorted Results",
        )
        assert csv_path.exists()


# ---------------------------------------------------------------------------
# Integration: CSV Content Validation
# ---------------------------------------------------------------------------

class TestCSVContentValidation:
    """Validate CSV output format and content correctness."""

    def test_csv_column_order(self, source_jobs, temp_output):
        """Verify CSV columns match expected order from config."""
        from config.config import CSV_COLUMNS

        aggregator = DataAggregator(similarity_threshold=0.8)
        collection = aggregator.aggregate(source_jobs)

        csv_path = CSVExporter.export_collection(
            collection,
            output_dir=temp_output,
            filename="columns_test.csv",
        )

        import csv
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            headers = next(reader)

        assert headers == CSV_COLUMNS

    def test_csv_encoding(self, source_jobs, temp_output):
        """Verify CSV is UTF-8 encoded."""
        aggregator = DataAggregator(similarity_threshold=0.8)
        collection = aggregator.aggregate(source_jobs)

        csv_path = CSVExporter.export_collection(
            collection,
            output_dir=temp_output,
            filename="encoding_test.csv",
        )

        # Read as bytes and decode
        raw = csv_path.read_bytes()
        decoded = raw.decode("utf-8")
        assert len(decoded) > 0