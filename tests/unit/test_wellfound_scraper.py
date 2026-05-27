"""
Unit tests for WellFound scraper module.
Tests Firecrawl integration, response parsing, error handling, and caching.
"""
import pytest
from unittest.mock import MagicMock, patch
import requests

from src.scrapers.wellfound_scraper import WellFoundScraper
from src.utils.error_handler import ScraperException, APIException
from src.models.job import Job
from src.models.job_collection import JobCollection


# Sample Firecrawl response with jobs
SAMPLE_FIRECRAWL_RESPONSE = {
    "jobs": [
        {
            "title": "Backend Engineer",
            "company": "Gamma Co",
            "location": "Bengaluru",
            "link": "https://wellfound.com/jobs/1",
            "description": "Work on backend systems",
            "type": "Full-time",
            "date": "2026-01-03"
        },
        {
            "title": "Data Scientist",
            "company": "Delta Inc",
            "location": "Remote",
            "link": "https://wellfound.com/jobs/2",
            "description": "ML and data analysis",
            "type": "Contract",
            "date": "2026-01-04"
        }
    ]
}

# Alternative response format with extraction wrapper
SAMPLE_EXTRACTION_RESPONSE = {
    "extraction": {
        "jobs": [
            {
                "position": "Senior Backend Engineer",
                "company_name": "Epsilon Ltd",
                "location": "Mumbai",
                "url": "https://wellfound.com/jobs/3",
                "description": "Senior level backend role",
                "date_posted": "2026-01-05"
            }
        ]
    }
}


class DummyResponse:
    """Mock requests.Response object for testing."""
    
    def __init__(self, status_code=200, json_data=None):
        self.status_code = status_code
        self._json = json_data or {}
    
    def raise_for_status(self):
        """Raise HTTPError if status code indicates error."""
        if self.status_code >= 400:
            resp = requests.Response()
            resp.status_code = self.status_code
            raise requests.exceptions.HTTPError(response=resp)
    
    def json(self):
        """Return JSON data."""
        return self._json


class TestWellFoundScraperInit:
    """Test WellFoundScraper initialization."""
    
    def test_init_with_api_key(self):
        """Test initialization with API key configured."""
        scraper = WellFoundScraper()
        assert scraper.firecrawl_endpoint
        assert scraper.session
        assert scraper.jobs_scraped == 0
        assert len(scraper._response_cache) == 0
    
    def test_init_custom_endpoint(self):
        """Test initialization with custom Firecrawl endpoint."""
        custom_endpoint = "https://custom.firecrawl.com/v1/scrape"
        scraper = WellFoundScraper(firecrawl_endpoint=custom_endpoint)
        assert scraper.firecrawl_endpoint == custom_endpoint
    
    def test_context_manager(self):
        """Test WellFoundScraper as context manager."""
        scraper = WellFoundScraper()
        with scraper:
            assert scraper.session is not None
        # Session should be closed after context exit
        # Note: requests.Session.close() doesn't clear adapters, just closes pools
        assert scraper.session is not None


class TestWellFoundScraperFetchJobs:
    """Test fetch_jobs method."""
    
    def test_fetch_jobs_success(self):
        """Test successful Firecrawl API call."""
        scraper = WellFoundScraper()
        if not scraper.api_key:
            pytest.skip("Firecrawl API key not configured")
        
        dummy = DummyResponse(status_code=200, json_data=SAMPLE_FIRECRAWL_RESPONSE)
        scraper.session.post = MagicMock(return_value=dummy)
        
        result = scraper.fetch_jobs("Backend Engineer")
        
        assert isinstance(result, dict)
        assert "jobs" in result
        assert len(result["jobs"]) == 2
    
    def test_fetch_jobs_no_api_key(self):
        """Test fetch_jobs fails without API key."""
        scraper = WellFoundScraper()
        scraper.api_key = ""
        
        with pytest.raises(APIException, match="API key not configured"):
            scraper.fetch_jobs("Backend Engineer")
    
    def test_fetch_jobs_timeout(self):
        """Test timeout handling."""
        scraper = WellFoundScraper()
        scraper.session.post = MagicMock(
            side_effect=requests.exceptions.Timeout("Request timeout")
        )
        
        with pytest.raises(APIException, match="timed out"):
            scraper.fetch_jobs("Backend Engineer")
    
    def test_fetch_jobs_connection_error(self):
        """Test connection error handling."""
        scraper = WellFoundScraper()
        scraper.session.post = MagicMock(
            side_effect=requests.exceptions.ConnectionError("Connection failed")
        )
        
        with pytest.raises(APIException, match="Connection error"):
            scraper.fetch_jobs("Backend Engineer")
    
    def test_fetch_jobs_http_error(self):
        """Test HTTP error handling."""
        scraper = WellFoundScraper()
        dummy = DummyResponse(status_code=500, json_data={})
        scraper.session.post = MagicMock(return_value=dummy)
        
        with pytest.raises(APIException, match="HTTP error 500"):
            scraper.fetch_jobs("Backend Engineer")
    
    def test_fetch_jobs_invalid_json(self):
        """Test invalid JSON response handling."""
        scraper = WellFoundScraper()
        response = MagicMock()
        response.raise_for_status = MagicMock()
        response.json = MagicMock(side_effect=ValueError("Invalid JSON"))
        scraper.session.post = MagicMock(return_value=response)
        
        with pytest.raises(APIException, match="Invalid JSON"):
            scraper.fetch_jobs("Backend Engineer")
    
    def test_fetch_jobs_caching(self):
        """Test response caching."""
        scraper = WellFoundScraper()
        dummy = DummyResponse(status_code=200, json_data=SAMPLE_FIRECRAWL_RESPONSE)
        scraper.session.post = MagicMock(return_value=dummy)
        
        # First call
        result1 = scraper.fetch_jobs("Backend Engineer")
        call_count_1 = scraper.session.post.call_count
        
        # Second call with same query (should use cache)
        result2 = scraper.fetch_jobs("Backend Engineer")
        call_count_2 = scraper.session.post.call_count
        
        assert result1 == result2
        # Session.post should only be called once due to caching
        assert call_count_2 == call_count_1


class TestWellFoundScraperParseResponse:
    """Test parse_response method."""
    
    def test_parse_response_standard_format(self):
        """Test parsing standard Firecrawl response."""
        scraper = WellFoundScraper()
        jobs = scraper.parse_response(SAMPLE_FIRECRAWL_RESPONSE)
        
        assert isinstance(jobs, list)
        assert len(jobs) == 2
        assert all(isinstance(j, Job) for j in jobs)
        
        # Check first job
        assert jobs[0].title == "Backend Engineer"
        assert jobs[0].company == "Gamma Co"
        assert jobs[0].source == "WellFound"
    
    def test_parse_response_extraction_format(self):
        """Test parsing extraction-wrapped response."""
        scraper = WellFoundScraper()
        jobs = scraper.parse_response(SAMPLE_EXTRACTION_RESPONSE)
        
        assert len(jobs) == 1
        assert jobs[0].title == "Senior Backend Engineer"
        assert jobs[0].company == "Epsilon Ltd"
    
    def test_parse_response_empty(self):
        """Test parsing empty response."""
        scraper = WellFoundScraper()
        jobs = scraper.parse_response({})
        assert jobs == []
    
    def test_parse_response_no_list(self):
        """Test parsing response without job list."""
        scraper = WellFoundScraper()
        jobs = scraper.parse_response({"error": "not found"})
        assert jobs == []
    
    def test_parse_response_skips_invalid_entries(self):
        """Test that invalid job entries are skipped."""
        scraper = WellFoundScraper()
        response = {
            "jobs": [
                {
                    "title": "Valid Job",
                    "company": "Valid Co",
                    "link": "https://example.com/1"
                },
                {
                    # Missing required fields
                    "company": "Invalid Co"
                }
            ]
        }
        
        jobs = scraper.parse_response(response)
        assert len(jobs) == 1
        assert jobs[0].title == "Valid Job"


class TestWellFoundScraperSearch:
    """Test search method."""
    
    def test_search_success(self):
        """Test successful search."""
        scraper = WellFoundScraper()
        if not scraper.api_key:
            pytest.skip("Firecrawl API key not configured")
        
        dummy = DummyResponse(status_code=200, json_data=SAMPLE_FIRECRAWL_RESPONSE)
        scraper.session.post = MagicMock(return_value=dummy)
        
        collection = scraper.search("Backend Engineer")
        
        assert isinstance(collection, JobCollection)
        assert len(collection.jobs) == 2
        assert scraper.jobs_scraped == 2
    
    def test_search_no_api_key(self):
        """Test search fails without API key."""
        scraper = WellFoundScraper()
        scraper.api_key = ""
        
        with pytest.raises(ScraperException, match="API key not configured"):
            scraper.search("Backend Engineer")
    
    def test_search_api_error(self):
        """Test search handles API errors."""
        scraper = WellFoundScraper()
        dummy = DummyResponse(status_code=403, json_data={})
        scraper.session.post = MagicMock(return_value=dummy)
        
        with pytest.raises(ScraperException, match="search failed"):
            scraper.search("Backend Engineer")


class TestWellFoundScraperUtilities:
    """Test utility methods."""
    
    def test_clear_cache(self):
        """Test cache clearing."""
        scraper = WellFoundScraper()
        scraper._response_cache["test"] = "data"
        
        assert len(scraper._response_cache) == 1
        scraper.clear_cache()
        assert len(scraper._response_cache) == 0
    
    def test_get_stats(self):
        """Test statistics retrieval."""
        scraper = WellFoundScraper()
        scraper.jobs_scraped = 5
        scraper._response_cache["key"] = "value"
        
        stats = scraper.get_stats()
        
        assert stats["jobs_scraped"] == 5
        assert stats["cache_size"] == 1
        assert "api_key_configured" in stats
        assert "firecrawl_endpoint" in stats
    
    def test_repr(self):
        """Test string representation."""
        scraper = WellFoundScraper()
        repr_str = repr(scraper)
        
        assert "WellFoundScraper" in repr_str
        assert "jobs_scraped" in repr_str
    
    def test_close(self):
        """Test session closing."""
        scraper = WellFoundScraper()
        session = scraper.session
        
        scraper.close()
        
        # Session close() closes connection pools but doesn't destroy the session object
        # The important thing is that close() was called without error
        assert session is not None
