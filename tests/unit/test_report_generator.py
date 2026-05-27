"""
Unit tests for ReportGenerator (Phase 4).
"""

import pytest
from pathlib import Path
from datetime import datetime

from src.models.job import Job
from src.models.job_collection import JobCollection
from src.exporters.report_generator import ReportGenerator


@pytest.fixture
def sample_collection():
    """Create a sample job collection."""
    collection = JobCollection()

    jobs_data = [
        ("Software Engineer", "Tech Corp", "Bangalore", "Naukri"),
        ("Data Scientist", "AI Labs", "Mumbai", "RemoteOK"),
        ("Frontend Developer", "Web Corp", "Bangalore", "WellFound"),
    ]

    for title, company, location, source in jobs_data:
        job = Job(
            title=title,
            company=company,
            location=location,
            job_type="Full-time",
            salary_range="10-15 LPA",
            description="Test job",
            application_link=f"https://example.com/{title.replace(' ', '_')}",
            source=source,
        )
        collection.add_job(job)

    return collection


@pytest.fixture
def empty_collection():
    """Create an empty job collection."""
    return JobCollection()


class TestGenerateReport:
    """Tests for ReportGenerator.generate_report."""

    def test_generate_contains_header(self, sample_collection):
        report = ReportGenerator.generate_report(
            sample_collection, job_title="Software Engineer"
        )
        assert "JOB SEARCH REPORT" in report
        assert "Software Engineer" in report
        assert "3" in report  # total jobs

    def test_generate_contains_source_breakdown(self, sample_collection):
        report = ReportGenerator.generate_report(sample_collection)
        assert "SOURCE BREAKDOWN" in report
        assert "Naukri" in report
        assert "RemoteOK" in report
        assert "WellFound" in report

    def test_generate_contains_collection_stats(self, sample_collection):
        report = ReportGenerator.generate_report(sample_collection)
        assert "COLLECTION STATISTICS" in report
        assert "Unique Companies" in report
        assert "Unique Locations" in report
        assert "Job Types" in report

    def test_generate_with_filters(self, sample_collection):
        filters = {"Location": "Bangalore", "Job Type": "Full-time"}
        report = ReportGenerator.generate_report(
            sample_collection, job_title="Engineer", filters=filters
        )
        assert "FILTERS APPLIED" in report
        assert "Location" in report
        assert "Job Type" in report

    def test_generate_with_metadata(self, sample_collection):
        metadata = {"Scraped From": "Naukri, RemoteOK, WellFound"}
        report = ReportGenerator.generate_report(
            sample_collection, additional_metadata=metadata
        )
        assert "METADATA" in report
        assert "Scraped From" in report

    def test_generate_with_export_path(self, sample_collection):
        report = ReportGenerator.generate_report(
            sample_collection, export_path="output/jobs_test.csv"
        )
        assert "EXPORT" in report
        assert "output/jobs_test.csv" in report

    def test_generate_empty_collection(self, empty_collection):
        report = ReportGenerator.generate_report(empty_collection)
        assert "0" in report or "No jobs found" in report

    def test_generate_returns_string(self, sample_collection):
        report = ReportGenerator.generate_report(sample_collection)
        assert isinstance(report, str)
        assert len(report) > 0


class TestDisplayReport:
    """Tests for ReportGenerator.display_report."""

    def test_display_prints_to_console(self, sample_collection, capsys):
        ReportGenerator.display_report(sample_collection, job_title="Test")
        captured = capsys.readouterr()
        assert "Test" in captured.out
        assert "JOB SEARCH REPORT" in captured.out


class TestSaveReport:
    """Tests for ReportGenerator.save_report."""

    def test_save_report_creates_file(self, sample_collection, tmp_path):
        filepath = ReportGenerator.save_report(
            sample_collection,
            output_dir=Path(tmp_path),
            job_title="Engineer",
        )
        assert filepath.exists()
        assert filepath.suffix == ".txt"

    def test_save_report_custom_filename(self, sample_collection, tmp_path):
        filepath = ReportGenerator.save_report(
            sample_collection,
            output_dir=Path(tmp_path),
            filename="custom_report.txt",
        )
        assert filepath.name == "custom_report.txt"

    def test_save_report_content(self, sample_collection, tmp_path):
        filepath = ReportGenerator.save_report(
            sample_collection,
            output_dir=Path(tmp_path),
            job_title="Software Developer",
            filename="test_report.txt",
        )
        content = filepath.read_text(encoding="utf-8")
        assert "Software Developer" in content
        assert "JOB SEARCH REPORT" in content
        assert "Unique Companies" in content

    def test_save_report_auto_generated_name(self, sample_collection, tmp_path):
        filepath = ReportGenerator.save_report(
            sample_collection,
            output_dir=Path(tmp_path),
            job_title="Software Engineer",
        )
        assert "report_" in filepath.name
        assert filepath.name.endswith(".txt")

    def test_save_report_empty_collection(self, empty_collection, tmp_path):
        filepath = ReportGenerator.save_report(
            empty_collection,
            output_dir=Path(tmp_path),
            job_title="Empty Search",
        )
        assert filepath.exists()
        content = filepath.read_text(encoding="utf-8")
        assert "Empty Search" in content


class TestQuickSummary:
    """Tests for ReportGenerator.quick_summary."""

    def test_quick_summary_basic(self, sample_collection):
        summary = ReportGenerator.quick_summary(
            sample_collection, job_title="Engineer"
        )
        assert "3" in summary
        assert "Engineer" in summary
        assert "Naukri" in summary

    def test_quick_summary_empty(self, empty_collection):
        summary = ReportGenerator.quick_summary(empty_collection)
        assert "0" in summary

    def test_quick_summary_returns_string(self, sample_collection):
        summary = ReportGenerator.quick_summary(sample_collection)
        assert isinstance(summary, str)