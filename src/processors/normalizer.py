"""
Data normalization processor for job listings.

Standardizes job titles, locations, salary formats, job types, and dates
across all three scraper sources (Naukri, RemoteOK, WellFound).
"""

import re
from datetime import datetime, timezone
from typing import Optional, List

from src.models.job import Job
from src.logger import setup_logger
from config.config import JOB_TYPE_MAPPING, LOCATION_MAPPING

logger = setup_logger(__name__)


class JobNormalizer:
    """
    Normalizes job listing data to a consistent format.

    Handles:
    - Job title standardization (title-case, noise removal)
    - Location normalization (city aliases, remote variants)
    - Salary conversion to a common human-readable format
    - Job type standardization (Full-time, Part-time, etc.)
    - Date formatting to ISO 8601 (YYYY-MM-DD) where possible
    - Company name cleanup
    """

    # ------------------------------------------------------------------
    # Job-title normalization
    # ------------------------------------------------------------------

    # Common noise tokens to strip from raw titles
    _TITLE_NOISE = re.compile(
        r"\b(urgent|immediate|opening|openings|vacancy|vacancies|"
        r"hiring|required|requirement|wanted|needed|apply now|"
        r"walk.?in|walk in)\b",
        re.IGNORECASE,
    )

    # Canonical title mappings (lower-case key → canonical form)
    _TITLE_ALIASES = {
        "sde": "Software Development Engineer",
        "sde-1": "Software Development Engineer I",
        "sde-2": "Software Development Engineer II",
        "sde1": "Software Development Engineer I",
        "sde2": "Software Development Engineer II",
        "swe": "Software Engineer",
        "ml engineer": "Machine Learning Engineer",
        "mle": "Machine Learning Engineer",
        "ai engineer": "Artificial Intelligence Engineer",
        "devops": "DevOps Engineer",
        "dev ops": "DevOps Engineer",
        "qa engineer": "Quality Assurance Engineer",
        "qa": "Quality Assurance Engineer",
        "ui developer": "Frontend Developer",
        "ui/ux developer": "UI/UX Developer",
        "full stack": "Full Stack Developer",
        "fullstack": "Full Stack Developer",
        "back end": "Backend Developer",
        "backend": "Backend Developer",
        "front end": "Frontend Developer",
        "frontend": "Frontend Developer",
        "data scientist": "Data Scientist",
        "data analyst": "Data Analyst",
        "data engineer": "Data Engineer",
        "product manager": "Product Manager",
        "pm": "Product Manager",
        "scrum master": "Scrum Master",
        "business analyst": "Business Analyst",
        "ba": "Business Analyst",
    }

    @classmethod
    def normalize_title(cls, title: Optional[str]) -> str:
        """
        Standardize a job title.

        Steps:
        1. Strip whitespace and HTML entities
        2. Remove noise words (urgent, hiring, etc.)
        3. Apply known alias mappings
        4. Title-case the result

        Args:
            title: Raw job title

        Returns:
            Normalized job title
        """
        if not title:
            return "Not Specified"

        title = str(title).strip()

        # Remove HTML tags
        title = re.sub(r"<[^>]+>", "", title)

        # Remove noise tokens
        title = cls._TITLE_NOISE.sub("", title)

        # Remove leading/trailing hyphens and dashes left after noise removal
        title = re.sub(r"^[\s\-–—]+|[\s\-–—]+$", "", title)

        # Collapse whitespace
        title = re.sub(r"\s+", " ", title).strip()

        # Check alias map (exact lower-case match)
        lower = title.lower()
        if lower in cls._TITLE_ALIASES:
            return cls._TITLE_ALIASES[lower]

        # Title-case and clean punctuation
        title = title.title()
        title = re.sub(r"[\*\[\]#@]", "", title).strip()

        return title if title else "Not Specified"

    # ------------------------------------------------------------------
    # Location normalization
    # ------------------------------------------------------------------

    # Remote variants
    _REMOTE_PATTERNS = re.compile(
        r"\b(remote|work from home|wfh|anywhere|distributed|virtual|online)\b",
        re.IGNORECASE,
    )

    # City/region alias map (lower-case key → canonical form)
    _LOCATION_ALIASES = {
        **{k.lower(): v for k, v in LOCATION_MAPPING.items()},
        "bengaluru": "Bangalore",
        "bangalore": "Bangalore",
        "new delhi": "Delhi",
        "delhi ncr": "Delhi NCR",
        "ncr": "Delhi NCR",
        "gurugram": "Gurugram",
        "gurgaon": "Gurugram",
        "noida": "Noida",
        "chennai": "Chennai",
        "madras": "Chennai",
        "kolkata": "Kolkata",
        "calcutta": "Kolkata",
        "ahmedabad": "Ahmedabad",
        "jaipur": "Jaipur",
        "kochi": "Kochi",
        "cochin": "Kochi",
        "trivandrum": "Thiruvananthapuram",
        "thiruvananthapuram": "Thiruvananthapuram",
        "coimbatore": "Coimbatore",
        "indore": "Indore",
        "bhopal": "Bhopal",
        "nagpur": "Nagpur",
        "visakhapatnam": "Visakhapatnam",
        "vizag": "Visakhapatnam",
        "usa": "United States",
        "us": "United States",
        "uk": "United Kingdom",
        "united kingdom": "United Kingdom",
        "canada": "Canada",
        "australia": "Australia",
        "germany": "Germany",
        "singapore": "Singapore",
    }

    @classmethod
    def normalize_location(cls, location: Optional[str]) -> str:
        """
        Standardize a location string.

        Args:
            location: Raw location string

        Returns:
            Normalized location string
        """
        if not location or not str(location).strip():
            return "Not Specified"

        location = str(location).strip()

        # Check for remote variants first
        if cls._REMOTE_PATTERNS.search(location):
            return "Remote"

        # Collapse whitespace
        location = re.sub(r"\s+", " ", location).strip()

        # Check alias map
        lower = location.lower()
        if lower in cls._LOCATION_ALIASES:
            return cls._LOCATION_ALIASES[lower]

        # Partial match: check if any alias key is contained in the location
        for key, canonical in cls._LOCATION_ALIASES.items():
            if key in lower:
                return canonical

        # Title-case as fallback
        return location.title()

    # ------------------------------------------------------------------
    # Salary normalization
    # ------------------------------------------------------------------

    # Patterns to extract numeric salary values
    _SALARY_RANGE_PATTERN = re.compile(
        r"(\d[\d,\.]*)\s*[-–to]+\s*(\d[\d,\.]*)", re.IGNORECASE
    )
    _SINGLE_VALUE_PATTERN = re.compile(r"(\d[\d,\.]+)")

    # Multiplier keywords
    _LPA_PATTERN = re.compile(r"\blpa\b", re.IGNORECASE)
    _K_PATTERN = re.compile(r"(?<=\d)k(?=[\s\-]|$)", re.IGNORECASE)
    _CR_PATTERN = re.compile(r"\bcr\b|\bcrore\b", re.IGNORECASE)
    _PER_MONTH_PATTERN = re.compile(r"per\s*month|/month|monthly", re.IGNORECASE)
    _PER_YEAR_PATTERN = re.compile(r"per\s*year|/year|annual|pa\b|p\.a\.", re.IGNORECASE)

    # Currency symbols
    _CURRENCY_MAP = {
        "₹": "INR",
        "$": "USD",
        "€": "EUR",
        "£": "GBP",
    }

    @classmethod
    def normalize_salary(cls, salary: Optional[str]) -> str:
        """
        Convert salary to a common human-readable format.

        Examples:
            "₹5-10 LPA"  → "INR 5 - 10 LPA"
            "$80k-$100k" → "USD 80 K - 100 K"
            "Not disclosed" → "Not Disclosed"

        Args:
            salary: Raw salary string

        Returns:
            Normalized salary string
        """
        if not salary or not str(salary).strip():
            return "Not Disclosed"

        salary = str(salary).strip()

        # Detect "not disclosed / not specified" variants
        if re.search(
            r"\b(not\s+disclosed|not\s+specified|confidential|negotiable|competitive)\b",
            salary,
            re.IGNORECASE,
        ):
            return "Not Disclosed"

        # Detect currency
        currency = ""
        for symbol, code in cls._CURRENCY_MAP.items():
            if symbol in salary:
                currency = code
                salary = salary.replace(symbol, "").strip()
                break

        # Detect unit by checking for suffixes on numbers
        unit = ""
        # Check for unit suffixes (k, K, LPA, Cr, etc.) attached to numbers
        unit_match = re.search(r"(\d+)\s*(k|K|lpa|cr|crore)(?:\b|$|\s*-)", salary, re.IGNORECASE)
        if unit_match:
            unit_suffix = unit_match.group(2).upper()
            if unit_suffix == "K":
                unit = "K"
            elif unit_suffix == "LPA":
                unit = "LPA"
            elif unit_suffix in ("CR", "CRORE"):
                unit = "Cr"

        if not unit:
            if cls._PER_MONTH_PATTERN.search(salary):
                unit = "/month"
            elif cls._PER_YEAR_PATTERN.search(salary):
                unit = "/year"

        # Strip unit keywords from salary for clean number extraction
        salary_clean = re.sub(
            r"\s*(lpa|k|cr|crore|per\s*month|/month|monthly|per\s*year|/year|annual|pa|p\.a\.)\s*",
            " ",
            salary,
            flags=re.IGNORECASE,
        ).strip()

        # Extract numeric values
        range_match = cls._SALARY_RANGE_PATTERN.search(salary_clean)
        if range_match:
            low = range_match.group(1).replace(",", "")
            high = range_match.group(2).replace(",", "")
            low_str = cls._format_number(low)
            high_str = cls._format_number(high)
            parts = [p for p in [currency, f"{low_str} - {high_str}" if unit else f"{low_str} - {high_str}", unit] if p]
            result = " ".join(parts)
            # Clean up double spaces
            return re.sub(r"\s+", " ", result).strip()

        single_match = cls._SINGLE_VALUE_PATTERN.search(salary_clean)
        if single_match:
            val = single_match.group(1).replace(",", "")
            val_str = cls._format_number(val)
            parts = [p for p in [currency, val_str, unit] if p]
            result = " ".join(parts)
            return re.sub(r"\s+", " ", result).strip()

        # Fallback: return cleaned original
        cleaned = re.sub(r"\s+", " ", salary).strip()
        return cleaned if cleaned else "Not Disclosed"

    @staticmethod
    def _format_number(num_str: str) -> str:
        """Format a numeric string, removing unnecessary decimals."""
        try:
            val = float(num_str)
            if val == int(val):
                return str(int(val))
            return f"{val:.1f}"
        except ValueError:
            return num_str

    # ------------------------------------------------------------------
    # Job type normalization
    # ------------------------------------------------------------------

    # Extended mapping beyond config
    _JOB_TYPE_MAP = {
        **{k.lower(): v for k, v in JOB_TYPE_MAPPING.items()},
        "full time": "Full-time",
        "full-time": "Full-time",
        "fulltime": "Full-time",
        "permanent": "Full-time",
        "regular": "Full-time",
        "part time": "Part-time",
        "part-time": "Part-time",
        "parttime": "Part-time",
        "contract": "Contract",
        "contractual": "Contract",
        "c2h": "Contract",
        "contract to hire": "Contract",
        "temporary": "Temporary",
        "temp": "Temporary",
        "internship": "Internship",
        "intern": "Internship",
        "trainee": "Internship",
        "apprentice": "Internship",
        "freelance": "Freelance",
        "consultant": "Freelance",
        "remote": "Full-time",          # "remote" alone usually means full-time remote
        "hybrid": "Full-time",          # hybrid is a work mode, default to full-time
    }

    @classmethod
    def normalize_job_type(cls, job_type: Optional[str]) -> str:
        """
        Standardize job type to one of the canonical values.

        Canonical values: Full-time, Part-time, Contract, Temporary,
        Internship, Freelance

        Args:
            job_type: Raw job type string

        Returns:
            Standardized job type
        """
        if not job_type or not str(job_type).strip():
            return "Full-time"

        lower = str(job_type).lower().strip()

        # Exact match
        if lower in cls._JOB_TYPE_MAP:
            return cls._JOB_TYPE_MAP[lower]

        # Partial match
        for key, canonical in cls._JOB_TYPE_MAP.items():
            if key in lower:
                return canonical

        # Default
        return "Full-time"

    # ------------------------------------------------------------------
    # Date normalization
    # ------------------------------------------------------------------

    # Relative date patterns
    _DAYS_AGO = re.compile(r"(\d+)\s+days?\s+ago", re.IGNORECASE)
    _HOURS_AGO = re.compile(r"(\d+)\s+hours?\s+ago", re.IGNORECASE)
    _WEEKS_AGO = re.compile(r"(\d+)\s+weeks?\s+ago", re.IGNORECASE)
    _MONTHS_AGO = re.compile(r"(\d+)\s+months?\s+ago", re.IGNORECASE)
    _TODAY = re.compile(r"^(today|just\s+posted)$", re.IGNORECASE)
    _YESTERDAY = re.compile(r"^yesterday$", re.IGNORECASE)

    @classmethod
    def normalize_date(cls, date_str: Optional[str]) -> Optional[str]:
        """
        Convert date strings to ISO 8601 format (YYYY-MM-DD) where possible.

        Handles:
        - ISO 8601 dates (pass-through)
        - Common date formats (DD/MM/YYYY, MM/DD/YYYY, etc.)
        - Relative dates ("3 days ago", "today", "yesterday")

        Args:
            date_str: Raw date string

        Returns:
            ISO 8601 date string or None if conversion not possible
        """
        if not date_str or not str(date_str).strip():
            return None

        date_str = str(date_str).strip()
        today = datetime.now(timezone.utc).date()

        # Already ISO 8601
        if re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
            return date_str

        # ISO 8601 datetime — extract date part
        iso_dt = re.match(r"^(\d{4}-\d{2}-\d{2})T", date_str)
        if iso_dt:
            return iso_dt.group(1)

        # Relative: today / just posted
        if cls._TODAY.match(date_str):
            return today.isoformat()

        # Relative: yesterday
        if cls._YESTERDAY.match(date_str):
            from datetime import timedelta
            return (today - timedelta(days=1)).isoformat()

        # Relative: N hours ago → today
        if cls._HOURS_AGO.match(date_str):
            return today.isoformat()

        # Relative: N days ago
        m = cls._DAYS_AGO.match(date_str)
        if m:
            from datetime import timedelta
            return (today - timedelta(days=int(m.group(1)))).isoformat()

        # Relative: N weeks ago
        m = cls._WEEKS_AGO.match(date_str)
        if m:
            from datetime import timedelta
            return (today - timedelta(weeks=int(m.group(1)))).isoformat()

        # Relative: N months ago (approximate)
        m = cls._MONTHS_AGO.match(date_str)
        if m:
            from datetime import timedelta
            return (today - timedelta(days=int(m.group(1)) * 30)).isoformat()

        # Try common formats
        for fmt in (
            "%d/%m/%Y",
            "%m/%d/%Y",
            "%d-%m-%Y",
            "%m-%d-%Y",
            "%d %b %Y",
            "%d %B %Y",
            "%B %d, %Y",
            "%b %d, %Y",
            "%Y/%m/%d",
        ):
            try:
                return datetime.strptime(date_str, fmt).date().isoformat()
            except ValueError:
                continue

        # Cannot parse — return original string unchanged
        logger.debug(f"Could not normalize date: '{date_str}' — keeping as-is")
        return date_str

    # ------------------------------------------------------------------
    # Company name normalization
    # ------------------------------------------------------------------

    _COMPANY_SUFFIXES = re.compile(
        r"\s+(Inc\.?|LLC\.?|Ltd\.?|Corp\.?|Co\.?|Pvt\.?|Private Limited|"
        r"Limited|Technologies|Technology|Solutions|Services|Systems|"
        r"Consulting|Consultancy|Group|Holdings|Ventures|Labs|Studio|Studios)$",
        re.IGNORECASE,
    )

    @classmethod
    def normalize_company(cls, company: Optional[str]) -> str:
        """
        Clean and standardize a company name.

        Args:
            company: Raw company name

        Returns:
            Normalized company name
        """
        if not company or not str(company).strip():
            return "Unknown Company"

        company = str(company).strip()

        # Remove HTML tags
        company = re.sub(r"<[^>]+>", "", company)

        # Collapse whitespace
        company = re.sub(r"\s+", " ", company).strip()

        # Title-case
        company = company.title()

        return company if company else "Unknown Company"

    # ------------------------------------------------------------------
    # Full Job object normalization
    # ------------------------------------------------------------------

    @classmethod
    def normalize_job(cls, job: Job) -> Job:
        """
        Apply all normalization steps to a Job object in-place.

        Args:
            job: Job instance to normalize

        Returns:
            The same Job instance with normalized fields
        """
        try:
            job.title = cls.normalize_title(job.title)
            job.company = cls.normalize_company(job.company)
            job.location = cls.normalize_location(job.location)
            job.job_type = cls.normalize_job_type(job.job_type)
            job.salary_range = cls.normalize_salary(job.salary_range)
            job.date_posted = cls.normalize_date(job.date_posted)

            logger.debug(f"Normalized job: {job.title} @ {job.company}")
        except Exception as exc:
            logger.error(f"Error normalizing job '{getattr(job, 'title', 'unknown')}': {exc}")

        return job

    @classmethod
    def normalize_jobs(cls, jobs: List[Job]) -> List[Job]:
        """
        Normalize a list of Job objects.

        Args:
            jobs: List of Job instances

        Returns:
            List of normalized Job instances
        """
        normalized = [cls.normalize_job(job) for job in jobs]
        logger.info(f"Normalized {len(normalized)} jobs")
        return normalized

    @classmethod
    def normalize_job_dict(cls, job_data: dict) -> dict:
        """
        Normalize a raw job data dictionary (before Job object creation).

        Useful for normalizing scraper output before validation.

        Args:
            job_data: Raw job data dictionary

        Returns:
            Normalized job data dictionary
        """
        try:
            normalized = dict(job_data)  # shallow copy
            normalized["title"] = cls.normalize_title(job_data.get("title"))
            normalized["company"] = cls.normalize_company(job_data.get("company"))
            normalized["location"] = cls.normalize_location(job_data.get("location"))
            normalized["job_type"] = cls.normalize_job_type(job_data.get("job_type"))
            normalized["salary_range"] = cls.normalize_salary(job_data.get("salary_range"))
            normalized["date_posted"] = cls.normalize_date(job_data.get("date_posted"))
            return normalized
        except Exception as exc:
            logger.error(f"Error normalizing job dict: {exc}")
            return job_data
