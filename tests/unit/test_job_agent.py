"""
Unit tests for JobAgent (Phase 5 orchestrator).
"""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock, ANY

from src.job_agent import JobAgent, ScrapeResult
from src.models.job import Job
from src.models.job_collection import JobCollection


@pytest.fixture
def agent():
    """Return a JobAgent instance with mocked scrapers."""
    return JobAgent(similarity_threshold=0.9, merge_sources=True)


class TestScrapeResult:
    """Tests for ScrapeResult data class."""

    def test_create_success(self):
        result = ScrapeResult("Naukri", [], success=True)
        assert result.source == "Naukri"
        assert result.count == 0
        assert result.success is True

    def test_create_with_error(self):
        result = ScrapeResult("RemoteOK", [], success=False, error="API down")
        assert result.success is False
        assert result.error == "API down"

    def test_repr(self):
        result = ScrapeResult("Naukri", [], success=True)
        assert "OK" in repr(result)

        result = ScrapeResult("RemoteOK", [], success=False, error="err")
        assert "FAILED" in repr(result)


class TestJobAgentInit:
    """Tests for JobAgent initialisation."""

    def test_init_defaults(self):
        agent = JobAgent()
        assert agent.aggregator is not None
        assert agent.naukri is None  # lazy initialisation
        assert agent.scrape_results == []

    def test_init_custom_threshold(self):
        agent = JobAgent(similarity_threshold=0.95, merge_sources=False)
        assert abs(agent.aggregator.deduplicator.similarity_threshold - 0.95) < 0.01


class TestScraperLazyInit:
    """Tests for lazy scraper initialisation."""

    def test_init_scrapers(self, agent):
        agent._init_scrapers()
        assert agent.naukri is not None
        assert agent.remoteok is not None
        assert agent.wellfound is not None

    def test_close_scrapers(self, agent):
        agent._init_scrapers()
        agent._close_scrapers()
        # Should not raise


class TestFetchFromNaukri:
    """Tests for fetch_from_naukri with mocked scraper."""

    def test_success(self, agent):
        mock_naukri = MagicMock()
        mock_job = Job(
            title="Engineer", company="C", location="L", job_type="F",
            salary_range="10", description="d",
            application_link="https://ex.com/1", source="Naukri",
        )
        mock_naukri.scrape.return_value = [mock_job]
        agent.naukri = mock_naukri

        result = agent.fetch_from_naukri("Engineer", pages=1)
        assert result.success is True
        assert result.count == 1
        assert result.source == "Naukri"

    def test_failure(self, agent):
        mock_naukri = MagicMock()
        mock_naukri.scrape.side_effect = Exception("Network error")
        agent.naukri = mock_naukri

        result = agent.fetch_from_naukri("Engineer")
        assert result.success is False
        assert "Network error" in result.error
        assert result.count == 0


class TestFetchFromRemoteOK:
    """Tests for fetch_from_remoteok with mocked scraper."""

    def test_success(self, agent):
        mock_remote = MagicMock()
        mock_job = Job(
            title="Engineer", company="C", location="Remote", job_type="F",
            salary_range="10", description="d",
            application_link="https://ex.com/1", source="RemoteOK",
        )
        mock_remote.fetch.return_value = [mock_job]
        agent.remoteok = mock_remote

        result = agent.fetch_from_remoteok("Engineer")
        assert result.success is True
        assert result.count == 1

    def test_failure(self, agent):
        mock_remote = MagicMock()
        mock_remote.fetch.side_effect = Exception("API error")
        agent.remoteok = mock_remote

        result = agent.fetch_from_remoteok("Engineer")
        assert result.success is False


class TestFetchFromWellFound:
    """Tests for fetch_from_wellfound with mocked scraper."""

    def test_success(self, agent):
        mock_wf = MagicMock()
        col = JobCollection()
        col.add_job(Job(
            title="Engineer", company="C", location="Remote", job_type="F",
            salary_range="10", description="d",
            application_link="https://ex.com/1", source="WellFound",
        ))
        mock_wf.search.return_value = col
        agent.wellfound = mock_wf

        result = agent.fetch_from_wellfound("Engineer")
        assert result.success is True
        assert result.count == 1

    def test_failure(self, agent):
        mock_wf = MagicMock()
        mock_wf.search.side_effect = Exception("Firecrawl error")
        agent.wellfound = mock_wf

        result = agent.fetch_from_wellfound("Engineer")
        assert result.success is False


class TestProcessResults:
    """Tests for process_results."""

    def test_process_empty(self, agent):
        collection = agent.process_results({})
        assert isinstance(collection, JobCollection)
        assert len(collection) == 0

    def test_process_with_jobs(self, agent):
        jobs = [
            Job(
                title="Engineer", company="Google", location="BLR",
                job_type="F", salary_range="10", description="d",
                application_link="https://ex.com/1", source="Naukri",
            ),
        ]
        collection = agent.process_results({"Naukri": jobs})
        assert len(collection) == 1


class TestExportAndReport:
    """Tests for export_to_csv and generate_report."""

    def test_export_to_csv(self, agent, tmp_path):
        col = JobCollection()
        col.add_job(Job(
            title="Engineer", company="C", location="L", job_type="F",
            salary_range="10", description="d",
            application_link="https://ex.com/1", source="Naukri",
        ))
        path = agent.export_to_csv(col, output_dir=tmp_path, job_title="test")
        assert path.exists()

    def test_generate_report(self, agent):
        col = JobCollection()
        col.add_job(Job(
            title="Engineer", company="C", location="L", job_type="F",
            salary_range="10", description="d",
            application_link="https://ex.com/1", source="Naukri",
        ))
        report = agent.generate_report(col, job_title="test")
        assert "JOB SEARCH REPORT" in report
        assert "test" in report


class TestSearch:
    """Tests for the full search pipeline with all scrapers mocked."""

    def test_search_all_sources(self, agent):
        agent._init_scrapers = MagicMock()
        agent._close_scrapers = MagicMock()
        agent.naukri = MagicMock()
        agent.naukri.scrape.return_value = [
            Job(title="Eng1", company="C1", location="L1", job_type="F",
                salary_range="10", description="d",
                application_link="https://ex.com/1", source="Naukri"),
        ]
        agent.remoteok = MagicMock()
        agent.remoteok.fetch.return_value = [
            Job(title="Eng2", company="C2", location="L2", job_type="F",
                salary_range="10", description="d",
                application_link="https://ex.com/2", source="RemoteOK"),
        ]
        agent.wellfound = MagicMock()
        col = JobCollection()
        col.add_job(Job(title="Eng3", company="C3", location="L3", job_type="F",
                        salary_range="10", description="d",
                        application_link="https://ex.com/3", source="WellFound"))
        agent.wellfound.search.return_value = col

        collection, csv_path = agent.search(
            job_title="Engineer",
            export_csv=False,
            show_report=False,
        )
        assert isinstance(collection, JobCollection)
        assert len(collection) >= 1
        assert len(agent.scrape_results) == 3

    def test_search_no_sources(self, agent):
        agent._init_scrapers = MagicMock()
        agent._close_scrapers = MagicMock()

        collection, csv_path = agent.search(
            job_title="Test",
            fetch_naukri=False,
            fetch_remoteok=False,
            fetch_wellfound=False,
            export_csv=False,
            show_report=False,
        )
        assert len(collection) == 0

    def test_search_single_source(self, agent):
        agent._init_scrapers = MagicMock()
        agent._close_scrapers = MagicMock()
        agent.naukri = MagicMock()
        agent.naukri.scrape.return_value = [
            Job(title="Eng", company="C", location="L", job_type="F",
                salary_range="10", description="d",
                application_link="https://ex.com/1", source="Naukri"),
        ]
        agent.remoteok = MagicMock()
        agent.wellfound = MagicMock()
        agent.wellfound.search = MagicMock(return_value=JobCollection())

        collection, csv_path = agent.search(
            job_title="Test",
            fetch_naukri=True,
            fetch_remoteok=False,
            fetch_wellfound=False,
            export_csv=False,
            show_report=False,
        )
        assert len(collection) == 1
        assert len(agent.scrape_results) == 1


class TestSearchSummary:
    """Tests for search_summary."""

    def test_summary_empty(self, agent):
        summary = agent.search_summary()
        assert "job_title" in summary
        assert summary["total_scraped"] == 0

    def test_summary_after_search(self, agent):
        agent._init_scrapers = MagicMock()
        agent._close_scrapers = MagicMock()
        agent.naukri = MagicMock()
        agent.naukri.scrape.return_value = []
        agent.remoteok = MagicMock()
        agent.remoteok.fetch.return_value = []
        agent.wellfound = MagicMock()
        agent.wellfound.search.return_value = JobCollection()

        agent.search(
            job_title="Test",
            export_csv=False,
            show_report=False,
        )
        summary = agent.search_summary()
        assert summary["total_scraped"] >= 0


class TestSearchAndReport:
    """Tests for search_and_report convenience method."""

    def test_search_and_report(self, agent):
        agent._init_scrapers = MagicMock()
        agent._close_scrapers = MagicMock()
        agent.naukri = MagicMock()
        agent.naukri.scrape.return_value = [
            Job(title="Eng", company="C", location="L", job_type="F",
                salary_range="10", description="d",
                application_link="https://ex.com/1", source="Naukri"),
        ]
        agent.remoteok = MagicMock()
        agent.remoteok.fetch.return_value = []
        agent.wellfound = MagicMock()
        agent.wellfound.search.return_value = JobCollection()

        collection, csv_path, report = agent.search_and_report(
            job_title="Test",
            output_dir=None,
        )
        assert len(collection) >= 0
        assert isinstance(report, str)