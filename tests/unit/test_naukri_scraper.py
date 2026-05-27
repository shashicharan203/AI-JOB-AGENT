"""
Unit tests for NaukriScraper.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from bs4 import BeautifulSoup

from src.scrapers.naukri_scraper import NaukriScraper
from src.models.job import Job
from src.utils.error_handler import ScraperException


class TestNaukriScraperInitialization:
    """Test NaukriScraper initialization."""
    
    def test_scraper_initialization(self):
        """Test scraper initializes with correct configuration."""
        scraper = NaukriScraper()
        
        assert scraper.base_url == "https://www.naukri.com"
        assert scraper.user_agents is not None
        assert len(scraper.user_agents) > 0
        assert scraper.timeout > 0
        assert scraper.jobs_scraped == 0
    
    def test_scraper_context_manager(self):
        """Test scraper works as context manager."""
        with NaukriScraper() as scraper:
            assert isinstance(scraper, NaukriScraper)
            assert scraper.session is not None


class TestNaukriScraperURLBuilding:
    """Test URL building methods."""
    
    @pytest.fixture
    def scraper(self):
        """Create scraper instance."""
        return NaukriScraper()
    
    def test_search_url_single_page(self, scraper):
        """Test building search URL for single page."""
        url = scraper.search("Software Engineer", page=1)
        
        assert "Software%20Engineer" in url or "Software+Engineer" in url
        assert "pageNo=1" in url
        assert scraper.base_url in url
    
    def test_search_url_multiple_pages(self, scraper):
        """Test building search URLs for different pages."""
        url1 = scraper.search("Python Developer", page=1)
        url2 = scraper.search("Python Developer", page=2)
        
        assert "pageNo=1" in url1
        assert "pageNo=2" in url2
        assert url1 != url2
    
    def test_search_url_special_characters(self, scraper):
        """Test search URL with special characters."""
        url = scraper.search("C++ Developer", page=1)
        
        assert url is not None
        assert scraper.base_url in url


class TestNaukriScraperDelay:
    """Test delay mechanisms."""
    
    @pytest.fixture
    def scraper(self):
        """Create scraper instance."""
        return NaukriScraper()
    
    def test_random_user_agent(self, scraper):
        """Test random user agent selection."""
        ua1 = scraper._get_random_user_agent()
        ua2 = scraper._get_random_user_agent()
        
        assert ua1 in scraper.user_agents
        assert ua2 in scraper.user_agents
    
    def test_random_delay_range(self, scraper):
        """Test random delay is within configured range."""
        for _ in range(10):
            delay = scraper._get_random_delay()
            assert scraper.delay_min <= delay <= scraper.delay_max
    
    @patch('time.sleep')
    def test_apply_delay(self, mock_sleep, scraper):
        """Test that apply_delay calls sleep."""
        scraper._apply_delay()
        
        mock_sleep.assert_called_once()
        call_arg = mock_sleep.call_args[0][0]
        assert scraper.delay_min <= call_arg <= scraper.delay_max


class TestNaukriScraperFetchPage:
    """Test page fetching."""
    
    @pytest.fixture
    def scraper(self):
        """Create scraper instance."""
        return NaukriScraper()
    
    @patch('requests.Session.get')
    def test_fetch_page_success(self, mock_get, scraper):
        """Test successful page fetch."""
        mock_response = Mock()
        mock_response.text = "<html><body>Test</body></html>"
        mock_response.status_code = 200
        mock_get.return_value = mock_response
        
        html = scraper.fetch_page("https://example.com")
        
        assert html == "<html><body>Test</body></html>"
        mock_get.assert_called_once()
    
    @patch('requests.Session.get')
    def test_fetch_page_timeout(self, mock_get, scraper):
        """Test fetch page timeout handling."""
        import requests
        
        mock_get.side_effect = requests.exceptions.Timeout()
        
        with pytest.raises(ScraperException, match="Timeout"):
            scraper.fetch_page("https://example.com")
    
    @patch('requests.Session.get')
    def test_fetch_page_connection_error(self, mock_get, scraper):
        """Test fetch page connection error handling."""
        import requests
        
        mock_get.side_effect = requests.exceptions.ConnectionError()
        
        with pytest.raises(ScraperException, match="Connection error"):
            scraper.fetch_page("https://example.com")
    
    @patch('requests.Session.get')
    def test_fetch_page_http_error(self, mock_get, scraper):
        """Test fetch page HTTP error handling."""
        import requests
        
        mock_response = Mock()
        mock_response.status_code = 404
        http_error = requests.exceptions.HTTPError()
        http_error.response = mock_response
        mock_get.side_effect = http_error
        
        with pytest.raises(ScraperException, match="HTTP error"):
            scraper.fetch_page("https://example.com")


class TestNaukriScraperParsing:
    """Test HTML parsing."""
    
    @pytest.fixture
    def scraper(self):
        """Create scraper instance."""
        return NaukriScraper()
    
    def test_parse_jobs_empty_html(self, scraper):
        """Test parsing empty HTML."""
        html = "<html><body></body></html>"
        jobs = scraper.parse_jobs(html)
        
        assert isinstance(jobs, list)
        assert len(jobs) == 0
    
    def test_parse_jobs_no_jobs_found(self, scraper):
        """Test parsing HTML with no job elements."""
        html = "<html><body><p>No jobs found</p></body></html>"
        jobs = scraper.parse_jobs(html)
        
        assert len(jobs) == 0
    
    def test_get_job_details_complete(self, scraper):
        """Test extracting complete job details."""
        html = """
        <article class="jobTuple">
            <a class="jobTitle" href="/jobs/123">Software Engineer</a>
            <a class="companyName">Tech Corp</a>
            <span class="location">Bangalore</span>
            <span class="expContinent">3 Years</span>
            <span class="salary">10-15 LPA</span>
            <span class="job-desc">Build software</span>
            <span class="jobType">Full-time</span>
            <span class="dt">2 days ago</span>
        </article>
        """
        
        soup = BeautifulSoup(html, 'html.parser')
        job_element = soup.find('article')
        
        job_data = scraper.get_job_details(job_element)
        
        assert job_data is not None
        assert job_data['title'] == 'Software Engineer'
        assert job_data['company'] == 'Tech Corp'
        assert job_data['location'] == 'Bangalore'
        assert job_data['source'] == 'Naukri'
    
    def test_get_job_details_missing_title(self, scraper):
        """Test extracting job details with missing title."""
        html = """
        <article class="jobTuple">
            <a class="companyName">Tech Corp</a>
            <span class="location">Bangalore</span>
        </article>
        """
        
        soup = BeautifulSoup(html, 'html.parser')
        job_element = soup.find('article')
        
        job_data = scraper.get_job_details(job_element)
        
        assert job_data is None  # Should return None if title is missing
    
    def test_get_job_details_relative_url(self, scraper):
        """Test converting relative URL to absolute."""
        html = """
        <article class="jobTuple">
            <a class="jobTitle" href="/jobs/123">Software Engineer</a>
            <a class="companyName">Tech Corp</a>
        </article>
        """
        
        soup = BeautifulSoup(html, 'html.parser')
        job_element = soup.find('article')
        
        job_data = scraper.get_job_details(job_element)
        
        assert job_data is not None
        assert job_data['application_link'].startswith('https://www.naukri.com')


class TestNaukriScraperScrape:
    """Test complete scraping functionality."""
    
    @pytest.fixture
    def scraper(self):
        """Create scraper instance."""
        return NaukriScraper()
    
    @patch.object(NaukriScraper, 'fetch_page')
    @patch.object(NaukriScraper, '_apply_delay')
    def test_scrape_single_page(self, mock_delay, mock_fetch, scraper):
        """Test scraping a single page."""
        # Mock HTML with job listings
        mock_html = """
        <article class="jobTuple">
            <a class="jobTitle" href="/jobs/1">Software Engineer</a>
            <a class="companyName">Tech Corp</a>
            <span class="location">Bangalore</span>
        </article>
        <article class="jobTuple">
            <a class="jobTitle" href="/jobs/2">Data Scientist</a>
            <a class="companyName">AI Labs</a>
            <span class="location">Mumbai</span>
        </article>
        """
        
        mock_fetch.return_value = mock_html
        
        jobs = scraper.scrape("Software Engineer", num_pages=1)
        
        assert len(jobs) == 2
        assert all(isinstance(job, Job) for job in jobs)
        assert jobs[0].source == 'Naukri'
        assert scraper.jobs_scraped == 2
    
    @patch.object(NaukriScraper, 'fetch_page')
    @patch.object(NaukriScraper, '_apply_delay')
    def test_scrape_multiple_pages(self, mock_delay, mock_fetch, scraper):
        """Test scraping multiple pages."""
        mock_html = """
        <article class="jobTuple">
            <a class="jobTitle" href="/jobs/1">Software Engineer</a>
            <a class="companyName">Tech Corp</a>
            <span class="location">Bangalore</span>
        </article>
        """
        
        mock_fetch.return_value = mock_html
        
        jobs = scraper.scrape("Software Engineer", num_pages=2)
        
        assert mock_fetch.call_count == 2
        assert mock_delay.call_count == 1  # Called between pages
        assert len(jobs) >= 2
    
    @patch.object(NaukriScraper, 'fetch_page')
    def test_scrape_respects_pagination_limit(self, mock_fetch, scraper):
        """Test that scraper respects pagination limit."""
        mock_html = """
        <article class="jobTuple">
            <a class="jobTitle" href="/jobs/1">Software Engineer</a>
            <a class="companyName">Tech Corp</a>
        </article>
        """
        
        mock_fetch.return_value = mock_html
        
        # Request more pages than limit
        jobs = scraper.scrape("Software Engineer", num_pages=100)
        
        # Should be limited to NAUKRI_PAGINATION_LIMIT
        assert mock_fetch.call_count <= scraper.pagination_limit
    
    @patch.object(NaukriScraper, 'fetch_page')
    def test_scrape_handles_empty_pages(self, mock_fetch, scraper):
        """Test scraper handles empty pages gracefully."""
        # First page has jobs, second page is empty
        mock_fetch.side_effect = [
            """
            <article class="jobTuple">
                <a class="jobTitle" href="/jobs/1">Software Engineer</a>
                <a class="companyName">Tech Corp</a>
            </article>
            """,
            "<html><body></body></html>"  # Empty second page
        ]
        
        jobs = scraper.scrape("Software Engineer", num_pages=2)
        
        # Should stop at first empty page
        assert len(jobs) == 1
    
    @patch.object(NaukriScraper, 'fetch_page')
    def test_scrape_fetch_error_on_first_page(self, mock_fetch, scraper):
        """Test that fetch error on first page raises exception."""
        mock_fetch.side_effect = ScraperException("Network error")
        
        with pytest.raises(ScraperException):
            scraper.scrape("Software Engineer", num_pages=1)
    
    @patch.object(NaukriScraper, 'fetch_page')
    @patch.object(NaukriScraper, '_apply_delay')
    def test_scrape_fetch_error_on_later_page(self, mock_delay, mock_fetch, scraper):
        """Test that fetch error on later pages continues gracefully."""
        mock_html = """
        <article class="jobTuple">
            <a class="jobTitle" href="/jobs/1">Software Engineer</a>
            <a class="companyName">Tech Corp</a>
        </article>
        """
        
        # First page succeeds, second page fails
        mock_fetch.side_effect = [
            mock_html,
            ScraperException("Network error")
        ]
        
        jobs = scraper.scrape("Software Engineer", num_pages=2)
        
        # Should return jobs from first page
        assert len(jobs) >= 1


class TestNaukriScraperRobustness:
    """Test scraper robustness and error handling."""
    
    @pytest.fixture
    def scraper(self):
        """Create scraper instance."""
        return NaukriScraper()
    
    def test_parse_jobs_invalid_html(self, scraper):
        """Test parsing invalid HTML."""
        invalid_html = "<html><body><div class=\"jobTuple\">Incomplete"
        
        # Should not raise, should return empty list or handle gracefully
        jobs = scraper.parse_jobs(invalid_html)
        assert isinstance(jobs, list)
    
    def test_get_job_details_malformed_element(self, scraper):
        """Test extracting from malformed element."""
        html = "<article class='jobTuple'><span>No structure</span></article>"
        
        soup = BeautifulSoup(html, 'html.parser')
        job_element = soup.find('article')
        
        job_data = scraper.get_job_details(job_element)
        
        # Should return None for malformed element
        assert job_data is None
    
    def test_scraper_repr(self, scraper):
        """Test string representation."""
        scraper.jobs_scraped = 5
        repr_str = repr(scraper)
        
        assert "NaukriScraper" in repr_str
        assert "jobs_scraped=5" in repr_str


class TestNaukriScraperIntegration:
    """Integration tests for scraper."""
    
    @patch.object(NaukriScraper, 'fetch_page')
    @patch.object(NaukriScraper, '_apply_delay')
    def test_complete_scraping_workflow(self, mock_delay, mock_fetch):
        """Test complete scraping workflow."""
        mock_html = """
        <article class="jobTuple">
            <a class="jobTitle" href="/jobs/1">Senior Software Engineer</a>
            <a class="companyName">Tech Innovations Inc</a>
            <span class="location">Bangalore</span>
            <span class="expContinent">5 Years</span>
            <span class="salary">15-20 LPA</span>
            <span class="job-desc">Lead development team</span>
            <span class="jobType">Full-time</span>
        </article>
        """
        
        mock_fetch.return_value = mock_html
        
        with NaukriScraper() as scraper:
            jobs = scraper.scrape("Senior Software Engineer", num_pages=1)
        
        assert len(jobs) == 1
        
        job = jobs[0]
        assert job.title == "Senior Software Engineer"
        assert job.company == "Tech Innovations Inc"
        assert job.location == "Bangalore"
        assert job.source == "Naukri"
        assert job.experience_required == "5 Years"
