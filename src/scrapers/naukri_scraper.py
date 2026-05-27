"""
Naukri.com job scraper using HTML scraping with BeautifulSoup.
Scrapes job listings from Naukri search results pages.
"""

import time
import random
from typing import List, Optional, Dict
from urllib.parse import urlencode, quote
import requests
from bs4 import BeautifulSoup
from pathlib import Path
from datetime import datetime
from config.config import OUTPUT_DIR

from src.models.job import Job
from src.logger import setup_logger
from src.utils.error_handler import ErrorHandler, ScraperException
from config.config import (
    NAUKRI_BASE_URL,
    NAUKRI_SEARCH_URL,
    USER_AGENTS,
    REQUEST_TIMEOUT,
    RETRY_ATTEMPTS,
    NAUKRI_DELAY_MIN,
    NAUKRI_DELAY_MAX,
    NAUKRI_PAGINATION_LIMIT,
)

logger = setup_logger(__name__)


class NaukriScraper:
    """
    Web scraper for Naukri.com job listings.
    Uses BeautifulSoup to parse HTML content.
    """
    
    def __init__(self):
        """Initialize Naukri scraper with configuration."""
        self.base_url = NAUKRI_BASE_URL
        self.search_url = NAUKRI_SEARCH_URL
        self.user_agents = USER_AGENTS
        self.timeout = REQUEST_TIMEOUT
        self.retry_attempts = RETRY_ATTEMPTS
        self.delay_min = NAUKRI_DELAY_MIN
        self.delay_max = NAUKRI_DELAY_MAX
        self.pagination_limit = NAUKRI_PAGINATION_LIMIT
        self.session = requests.Session()
        self.jobs_scraped = 0
        
        logger.info("NaukriScraper initialized")
    
    def _get_random_user_agent(self) -> str:
        """
        Get a random user agent string.
        
        Returns:
            Random user agent string
        """
        return random.choice(self.user_agents)
    
    def _get_random_delay(self) -> float:
        """
        Get a random delay between requests.
        
        Returns:
            Random delay in seconds
        """
        return random.uniform(self.delay_min, self.delay_max)
    
    def _apply_delay(self) -> None:
        """Apply random delay between requests to avoid rate limiting."""
        delay = self._get_random_delay()
        logger.debug(f"Applying delay of {delay:.2f} seconds")
        time.sleep(delay)
    
    def search(self, job_title: str, page: int = 1) -> str:
        """
        Build search URL for given job title and page.
        
        Args:
            job_title: Job title/keyword to search
            page: Page number (1-indexed)
            
        Returns:
            Search URL
        """
        # Naukri search URL format
        encoded_title = quote(job_title)
        # Naukri uses specific URL pattern for search
        search_url = f"{self.base_url}/search?k={encoded_title}&pageNo={page}"
        
        logger.debug(f"Generated search URL: {search_url}")
        return search_url
    
    @ErrorHandler.retry_on_error(max_attempts=3, delay=2.0, backoff=2.0)
    def fetch_page(self, url: str) -> str:
        """
        Fetch HTML content from URL with error handling and retries.
        
        Args:
            url: URL to fetch
            
        Returns:
            HTML content as string
            
        Raises:
            ScraperException: If fetching fails after retries
        """
        try:
            headers = {
                'User-Agent': self._get_random_user_agent(),
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }
            
            logger.debug(f"Fetching URL: {url}")
            response = self.session.get(
                url,
                headers=headers,
                timeout=self.timeout,
                allow_redirects=True
            )
            
            response.raise_for_status()
            logger.debug(f"Successfully fetched {url} (Status: {response.status_code})")
            
            return response.text
        
        except requests.exceptions.Timeout:
            logger.error(f"Timeout while fetching {url}")
            raise ScraperException(f"Timeout fetching {url}")
        
        except requests.exceptions.ConnectionError:
            logger.error(f"Connection error while fetching {url}")
            raise ScraperException(f"Connection error fetching {url}")
        
        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error {e.response.status_code} while fetching {url}")
            raise ScraperException(f"HTTP error {e.response.status_code}")
        
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            raise ScraperException(f"Error fetching page: {e}")
    
    def parse_jobs(self, html: str) -> List[Dict]:
        """
        Parse job listings from HTML content.
        
        Args:
            html: HTML content to parse
            
        Returns:
            List of job data dictionaries
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            jobs = []
            
            # Find all job cards (Naukri uses div[type="tuple"] with class "row")
            job_elements = soup.find_all('div', attrs={'type': 'tuple'})
            
            logger.info(f"Found {len(job_elements)} job elements on page")

            # If no job elements found, dump the HTML for debugging
            if len(job_elements) == 0:
                try:
                    debug_dir = Path(OUTPUT_DIR) / "debug" / "naukri"
                    debug_dir.mkdir(parents=True, exist_ok=True)
                    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                    debug_file = debug_dir / f"naukri_{ts}.html"
                    with open(debug_file, "w", encoding="utf-8") as f:
                        f.write(html)
                    logger.warning(f"Naukri HTML dumped to {debug_file} for inspection")
                except Exception as e:
                    logger.error(f"Failed to write debug HTML: {e}")
            
            for job_element in job_elements:
                try:
                    job_data = self.get_job_details(job_element)
                    if job_data:
                        jobs.append(job_data)
                except Exception as e:
                    logger.warning(f"Error parsing individual job: {e}")
                    continue
            
            logger.info(f"Successfully parsed {len(jobs)} jobs")
            return jobs
        
        except Exception as e:
            logger.error(f"Error parsing jobs from HTML: {e}")
            raise ScraperException(f"Error parsing jobs: {e}")
    
    def get_job_details(self, job_element) -> Optional[Dict]:
        """
        Extract job details from a job element.
        
        Args:
            job_element: BeautifulSoup element containing job info
            
        Returns:
            Dictionary with job details or None if parsing fails
        """
        try:
            job_data = {}
            
            # Extract job title
            title_elem = job_element.find('a', id='jdUrl')
            if title_elem:
                job_data['title'] = title_elem.get_text(strip=True)
            else:
                logger.debug("Could not find job title")
                return None
            
            # Extract company name (span with class 'org')
            company_elem = job_element.find('span', class_='org')
            if company_elem:
                job_data['company'] = company_elem.get_text(strip=True)
            else:
                logger.debug("Could not find company name")
                return None
            
            # Extract location (span with class 'loc')
            location_elem = job_element.find('span', class_='loc')
            if location_elem:
                loc_text = location_elem.get_text(strip=True)
                job_data['location'] = loc_text if loc_text else 'Not Specified'
            else:
                job_data['location'] = 'Not Specified'
            
            # Extract experience requirement (span with class 'exp')
            experience_elem = job_element.find('span', class_='exp')
            if experience_elem:
                exp_text = experience_elem.get_text(strip=True)
                job_data['experience_required'] = exp_text if exp_text else None
            else:
                job_data['experience_required'] = None
            
            # Extract salary (span with class 'salary')
            salary_elem = job_element.find('span', class_='salary')
            if salary_elem:
                sal_text = salary_elem.get_text(strip=True)
                job_data['salary_range'] = sal_text if sal_text else None
            else:
                job_data['salary_range'] = None
            
            # Extract job description/summary (span with class 'skill')
            description_elem = job_element.find('span', class_='skill')
            if description_elem:
                job_data['description'] = description_elem.get_text(strip=True)
            else:
                job_data['description'] = ''
            
            # Extract job type (span with class 'jobType' or 'action jobType')
            job_type_elem = job_element.find('span', class_='jobType')
            if job_type_elem:
                job_data['job_type'] = job_type_elem.get_text(strip=True)
            else:
                job_data['job_type'] = 'Full-time'
            
            # Extract application link (a with id='jdUrl')
            link_elem = job_element.find('a', id='jdUrl')
            if link_elem and link_elem.get('href'):
                href = link_elem.get('href')
                if href.startswith('/'):
                    job_data['application_link'] = f"{self.base_url}{href}"
                else:
                    job_data['application_link'] = href
            else:
                logger.debug("Could not find application link")
                return None
            
            # Add source
            job_data['source'] = 'Naukri'
            
            # Add date posted (span with class 'date')
            posted_elem = job_element.find('span', class_='date')
            if posted_elem:
                job_data['date_posted'] = posted_elem.get_text(strip=True)
            else:
                job_data['date_posted'] = None
            
            logger.debug(f"Extracted job: {job_data.get('title')} from {job_data.get('company')}")
            return job_data
        
        except Exception as e:
            logger.error(f"Error extracting job details: {e}")
            return None
    
    def scrape(self, job_title: str, num_pages: int = 1) -> List[Job]:
        """
        Scrape jobs for given job title across multiple pages.
        
        Args:
            job_title: Job title to search
            num_pages: Number of pages to scrape (max: pagination_limit)
            
        Returns:
            List of Job objects
            
        Raises:
            ScraperException: If scraping fails
        """
        logger.info(f"Starting Naukri scrape for '{job_title}' ({num_pages} pages)")
        
        # Limit pages to configured maximum
        num_pages = min(num_pages, self.pagination_limit)
        
        all_jobs = []
        
        for page in range(1, num_pages + 1):
            try:
                logger.info(f"Scraping page {page}/{num_pages}")
                
                # Build search URL
                search_url = self.search(job_title, page=page)
                
                # Fetch page
                html = self.fetch_page(search_url)
                
                # Parse jobs
                jobs_data = self.parse_jobs(html)
                
                if not jobs_data:
                    logger.warning(f"No jobs found on page {page}")
                    break
                
                # Convert to Job objects
                for job_data in jobs_data:
                    try:
                        job = Job(
                            title=job_data.get('title', ''),
                            company=job_data.get('company', ''),
                            location=job_data.get('location', ''),
                            job_type=job_data.get('job_type', 'Full-time'),
                            salary_range=job_data.get('salary_range'),
                            description=job_data.get('description', ''),
                            application_link=job_data.get('application_link', ''),
                            source='Naukri',
                            date_posted=job_data.get('date_posted'),
                            experience_required=job_data.get('experience_required'),
                        )
                        all_jobs.append(job)
                        self.jobs_scraped += 1
                    except Exception as e:
                        logger.warning(f"Error creating Job object: {e}")
                        continue
                
                # Apply delay before next page request
                if page < num_pages:
                    self._apply_delay()
            
            except ScraperException as e:
                logger.error(f"Error scraping page {page}: {e}")
                if page == 1:
                    # If first page fails, raise exception
                    raise
                else:
                    # If later pages fail, continue with what we have
                    logger.warning(f"Skipping page {page} due to error")
                    continue
        
        logger.info(f"Scraping complete. Total jobs scraped: {self.jobs_scraped}")
        return all_jobs
    
    def close(self) -> None:
        """Close the session."""
        if self.session:
            self.session.close()
            logger.info("NaukriScraper session closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
    
    def __repr__(self) -> str:
        """String representation."""
        return f"NaukriScraper(jobs_scraped={self.jobs_scraped})"
