"""
Configuration module for Job Agent.
Loads environment variables and provides centralized configuration access.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent

# ============================================================================
# API Configuration
# ============================================================================

FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY", "")

# ============================================================================
# Platform URLs
# ============================================================================

NAUKRI_BASE_URL = "https://www.naukri.com"
NAUKRI_SEARCH_URL = "https://www.naukri.com/search?k={job_title}"

REMOTEOK_BASE_URL = "https://remoteok.com"
REMOTEOK_API_URL = "https://remoteok.com/api"

WELLFOUND_BASE_URL = "https://wellfound.com"
WELLFOUND_SEARCH_URL = "https://wellfound.com/jobs?query={job_title}"

# ============================================================================
# Search Configuration
# ============================================================================

DEFAULT_JOB_TITLE = os.getenv("DEFAULT_JOB_TITLE", "Software Engineer")
DEFAULT_LOCATION = os.getenv("DEFAULT_LOCATION", "India")

# ============================================================================
# Request Configuration
# ============================================================================

REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))
RETRY_ATTEMPTS = int(os.getenv("RETRY_ATTEMPTS", "3"))
DELAY_BETWEEN_REQUESTS = int(os.getenv("DELAY_BETWEEN_REQUESTS", "2"))

# User agents for requests
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
]

# ============================================================================
# Logging Configuration
# ============================================================================

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE_PATH = os.getenv("LOG_FILE_PATH", "logs/job_agent.log")

# Create logs directory if it doesn't exist
LOGS_DIR = PROJECT_ROOT / "logs"
LOGS_DIR.mkdir(exist_ok=True)

# ============================================================================
# CSV Export Configuration
# ============================================================================

CSV_OUTPUT_DIR = os.getenv("CSV_OUTPUT_DIR", "output")
OUTPUT_DIR = PROJECT_ROOT / CSV_OUTPUT_DIR
OUTPUT_DIR.mkdir(exist_ok=True)

INCLUDE_SALARY_INFO = os.getenv("INCLUDE_SALARY_INFO", "True").lower() == "true"

# CSV column names
CSV_COLUMNS = [
    "Job Title",
    "Company Name",
    "Location",
    "Job Type",
    "Salary Range",
    "Job Description",
    "Application Link",
    "Source",
    "Date Posted",
    "Experience Required",
]

# ============================================================================
# Data Processing Configuration
# ============================================================================

# Job type standardization mapping
JOB_TYPE_MAPPING = {
    "full-time": "Full-time",
    "fulltime": "Full-time",
    "part-time": "Part-time",
    "parttime": "Part-time",
    "contract": "Contract",
    "temporary": "Temporary",
    "internship": "Internship",
    "freelance": "Freelance",
}

# Location normalization (example mappings)
LOCATION_MAPPING = {
    "bangalore": "Bangalore",
    "bengaluru": "Bangalore",
    "delhi": "Delhi",
    "mumbai": "Mumbai",
    "hyderabad": "Hyderabad",
    "pune": "Pune",
}

# ============================================================================
# Deduplication Configuration
# ============================================================================

# Similarity threshold for fuzzy matching (0-100)
FUZZY_MATCH_THRESHOLD = 85

# ============================================================================
# Scraper Configuration
# ============================================================================

# Naukri scraper settings
NAUKRI_PAGINATION_LIMIT = 10  # Number of pages to scrape
NAUKRI_DELAY_MIN = 2
NAUKRI_DELAY_MAX = 5

# RemoteOK scraper settings
REMOTEOK_PAGE_LIMIT = 100

# WellFound scraper settings (Firecrawl)
WELLFOUND_WAIT_FOR_SELECTOR = None  # CSS selector to wait for before extracting data
