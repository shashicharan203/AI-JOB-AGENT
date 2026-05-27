import pytest
from unittest.mock import MagicMock
import requests

from src.scrapers.remoteok_scraper import RemoteOKScraper
from src.utils.error_handler import ScraperException
from src.models.job import Job


SAMPLE_RESPONSE = [
    # metadata or empty object sometimes present in remoteok responses
    {"id": "meta", "date": "meta"},
    {
        "id": 1,
        "position": "Senior Python Developer",
        "company": "Acme Inc",
        "location": "Anywhere",
        "url": "https://remoteok.com/remote-jobs/1",
        "tags": ["python", "backend"],
        "type": "Full-time",
        "date": "2026-01-01"
    },
    {
        "id": 2,
        "position": "Frontend Engineer",
        "company": "Beta LLC",
        "location": "Remote",
        "url": "https://remoteok.com/remote-jobs/2",
        "tags": ["javascript", "react"],
        "type": "Contract",
        "date": "2026-01-02"
    }
]


class DummyResponse:
    def __init__(self, status_code=200, json_data=None):
        self.status_code = status_code
        self._json = json_data or []

    def raise_for_status(self):
        if self.status_code >= 400:
            resp = requests.Response()
            resp.status_code = self.status_code
            raise requests.exceptions.HTTPError(response=resp)

    def json(self):
        return self._json


def test_fetch_jobs_success(monkeypatch):
    scraper = RemoteOKScraper()
    dummy = DummyResponse(status_code=200, json_data=SAMPLE_RESPONSE)

    mock_get = MagicMock(return_value=dummy)
    scraper.session.get = mock_get

    jobs = scraper.fetch()

    # Should create Job objects for the two valid entries
    assert isinstance(jobs, list)
    assert all(isinstance(j, Job) for j in jobs)
    titles = [j.title for j in jobs]
    assert "Senior Python Developer" in titles
    assert "Frontend Engineer" in titles


def test_fetch_jobs_filter_by_title(monkeypatch):
    scraper = RemoteOKScraper()
    dummy = DummyResponse(status_code=200, json_data=SAMPLE_RESPONSE)
    scraper.session.get = MagicMock(return_value=dummy)

    jobs = scraper.fetch(job_title="Python")
    assert len(jobs) == 1
    assert jobs[0].title == "Senior Python Developer"


def test_fetch_jobs_http_error(monkeypatch):
    scraper = RemoteOKScraper()
    dummy = DummyResponse(status_code=500, json_data=None)
    scraper.session.get = MagicMock(return_value=dummy)

    with pytest.raises(ScraperException):
        scraper.fetch()


def test_parse_response_skips_incomplete_items():
    scraper = RemoteOKScraper()
    # Create an item missing company or title
    malformed = [{"id": 10, "position": None, "company": None, "url": None}]
    parsed = scraper.parse_response(malformed)
    assert parsed == []
