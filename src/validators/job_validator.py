"""
Data validation module for job listings.
Validates required fields, URL formats, date formats, and sanitizes text fields.
"""

import re
from datetime import datetime
from typing import Optional, List, Tuple
from urllib.parse import urlparse

from src.logger import setup_logger

logger = setup_logger(__name__)


class ValidationError:
    """Represents a single validation error."""

    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message

    def __repr__(self) -> str:
        return f"ValidationError(field='{self.field}', message='{self.message}')"

    def __str__(self) -> str:
        return f"[{self.field}] {self.message}"


class ValidationResult:
    """
    Result of a validation operation.

    Attributes:
        is_valid: Whether validation passed
        errors: List of ValidationError objects
        warnings: List of warning messages
    """

    def __init__(self):
        self.is_valid: bool = True
        self.errors: List[ValidationError] = []
        self.warnings: List[str] = []

    def add_error(self, field: str, message: str) -> None:
        """Add a validation error and mark result as invalid."""
        self.errors.append(ValidationError(field, message))
        self.is_valid = False

    def add_warning(self, message: str) -> None:
        """Add a warning (does not affect validity)."""
        self.warnings.append(message)

    def __bool__(self) -> bool:
        return self.is_valid

    def __repr__(self) -> str:
        return (
            f"ValidationResult(is_valid={self.is_valid}, "
            f"errors={len(self.errors)}, warnings={len(self.warnings)})"
        )


class JobValidator:
    """
    Validates job listing data.

    Performs:
    - Required field checks (title, company, application_link)
    - URL format validation
    - Date format validation
    - Text field sanitization checks
    - Source value validation
    """

    VALID_SOURCES = {"Naukri", "RemoteOK", "WellFound"}

    # Accepted ISO 8601 date patterns and common human-readable patterns
    DATE_PATTERNS: List[re.Pattern] = [
        re.compile(r"^\d{4}-\d{2}-\d{2}$"),                          # 2024-01-15
        re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"),        # ISO 8601 datetime
        re.compile(r"^\d{1,2}/\d{1,2}/\d{4}$"),                      # 01/15/2024
        re.compile(r"^\d{1,2}-\d{1,2}-\d{4}$"),                      # 01-15-2024
        re.compile(
            r"^\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}$",
            re.IGNORECASE,
        ),                                                             # 15 Jan 2024
        re.compile(r"^\d+\s+days?\s+ago$", re.IGNORECASE),           # 3 days ago
        re.compile(r"^\d+\s+hours?\s+ago$", re.IGNORECASE),          # 5 hours ago
        re.compile(r"^(today|yesterday)$", re.IGNORECASE),            # today / yesterday
        re.compile(r"^just\s+posted$", re.IGNORECASE),                # just posted
        re.compile(r"^\d+\s+weeks?\s+ago$", re.IGNORECASE),          # 2 weeks ago
        re.compile(r"^\d+\s+months?\s+ago$", re.IGNORECASE),         # 1 month ago
    ]

    # Maximum allowed lengths for text fields
    MAX_LENGTHS = {
        "title": 200,
        "company": 200,
        "location": 200,
        "description": 5000,
        "salary_range": 200,
        "experience_required": 200,
    }

    # -------------------------------------------------------------------------
    # Individual field validators
    # -------------------------------------------------------------------------

    @staticmethod
    def validate_title(title: Optional[str]) -> Tuple[bool, Optional[str]]:
        """
        Validate job title field.

        Args:
            title: Job title string

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not title or not str(title).strip():
            return False, "Job title is required and cannot be empty"

        title = str(title).strip()

        if len(title) > JobValidator.MAX_LENGTHS["title"]:
            return False, (
                f"Job title exceeds maximum length of "
                f"{JobValidator.MAX_LENGTHS['title']} characters"
            )

        # Warn if title looks like garbage (all special chars)
        if re.match(r"^[^a-zA-Z0-9]+$", title):
            return False, "Job title contains no alphanumeric characters"

        return True, None

    @staticmethod
    def validate_company(company: Optional[str]) -> Tuple[bool, Optional[str]]:
        """
        Validate company name field.

        Args:
            company: Company name string

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not company or not str(company).strip():
            return False, "Company name is required and cannot be empty"

        company = str(company).strip()

        if len(company) > JobValidator.MAX_LENGTHS["company"]:
            return False, (
                f"Company name exceeds maximum length of "
                f"{JobValidator.MAX_LENGTHS['company']} characters"
            )

        if re.match(r"^[^a-zA-Z0-9]+$", company):
            return False, "Company name contains no alphanumeric characters"

        return True, None

    @staticmethod
    def validate_url(url: Optional[str]) -> Tuple[bool, Optional[str]]:
        """
        Validate URL format.

        Args:
            url: URL string to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not url or not str(url).strip():
            return False, "Application link is required and cannot be empty"

        url = str(url).strip()

        try:
            parsed = urlparse(url)
            if not parsed.scheme:
                return False, f"URL missing scheme (http/https): {url}"
            if parsed.scheme not in ("http", "https"):
                return False, f"URL scheme must be http or https, got: {parsed.scheme}"
            if not parsed.netloc:
                return False, f"URL missing domain/netloc: {url}"
            return True, None
        except Exception as exc:
            return False, f"Invalid URL format: {url} ({exc})"

    @staticmethod
    def validate_source(source: Optional[str]) -> Tuple[bool, Optional[str]]:
        """
        Validate source platform value.

        Args:
            source: Source platform string

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not source or not str(source).strip():
            return False, "Source is required and cannot be empty"

        if source not in JobValidator.VALID_SOURCES:
            return False, (
                f"Invalid source '{source}'. "
                f"Must be one of: {sorted(JobValidator.VALID_SOURCES)}"
            )

        return True, None

    @staticmethod
    def validate_date(date_str: Optional[str]) -> Tuple[bool, Optional[str]]:
        """
        Validate date format.

        Accepts ISO 8601 dates, common date formats, and human-readable
        relative dates (e.g. "3 days ago", "today").

        Args:
            date_str: Date string to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not date_str or not str(date_str).strip():
            # Date is optional; empty is acceptable
            return True, None

        date_str = str(date_str).strip()

        # Check against known patterns
        for pattern in JobValidator.DATE_PATTERNS:
            if pattern.match(date_str):
                return True, None

        # Try parsing as ISO 8601 via datetime
        for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%d/%m/%Y", "%m/%d/%Y"):
            try:
                datetime.strptime(date_str, fmt)
                return True, None
            except ValueError:
                continue

        return False, f"Unrecognised date format: '{date_str}'"

    @staticmethod
    def sanitize_text(text: Optional[str]) -> str:
        """
        Sanitize a text field by stripping leading/trailing whitespace,
        collapsing internal whitespace, and removing control characters.

        Args:
            text: Text to sanitize

        Returns:
            Sanitized text string
        """
        if not text:
            return ""

        text = str(text)

        # Remove null bytes and other control characters (except newlines/tabs)
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

        # Collapse multiple spaces/tabs into a single space
        text = re.sub(r"[ \t]+", " ", text)

        # Collapse multiple newlines into at most two
        text = re.sub(r"\n{3,}", "\n\n", text)

        return text.strip()

    @staticmethod
    def check_text_length(
        value: Optional[str], field: str, max_length: Optional[int] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Check that a text field does not exceed the maximum allowed length.

        Args:
            value: Text value to check
            field: Field name (used for error messages and default max lookup)
            max_length: Override maximum length; uses MAX_LENGTHS if None

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not value:
            return True, None

        limit = max_length or JobValidator.MAX_LENGTHS.get(field)
        if limit and len(str(value)) > limit:
            return False, (
                f"'{field}' exceeds maximum length of {limit} characters "
                f"(got {len(str(value))})"
            )

        return True, None

    # -------------------------------------------------------------------------
    # Full job-dict validator
    # -------------------------------------------------------------------------

    @classmethod
    def validate_job_dict(cls, job_data: dict) -> ValidationResult:
        """
        Validate a raw job data dictionary.

        Checks all required and optional fields and returns a
        :class:`ValidationResult` describing any errors or warnings.

        Args:
            job_data: Dictionary containing raw job data

        Returns:
            ValidationResult with is_valid flag, errors, and warnings
        """
        result = ValidationResult()

        if not isinstance(job_data, dict):
            result.add_error("job_data", "Job data must be a dictionary")
            return result

        # --- Required fields ---
        title_ok, title_err = cls.validate_title(job_data.get("title"))
        if not title_ok:
            result.add_error("title", title_err)

        company_ok, company_err = cls.validate_company(job_data.get("company"))
        if not company_ok:
            result.add_error("company", company_err)

        url_ok, url_err = cls.validate_url(job_data.get("application_link"))
        if not url_ok:
            result.add_error("application_link", url_err)

        source_ok, source_err = cls.validate_source(job_data.get("source"))
        if not source_ok:
            result.add_error("source", source_err)

        # --- Optional fields ---
        date_ok, date_err = cls.validate_date(job_data.get("date_posted"))
        if not date_ok:
            result.add_warning(f"date_posted: {date_err}")

        # Text length checks for optional fields
        for field in ("location", "description", "salary_range", "experience_required"):
            len_ok, len_err = cls.check_text_length(job_data.get(field), field)
            if not len_ok:
                result.add_warning(len_err)

        # Warn about empty optional fields
        if not job_data.get("location", "").strip():
            result.add_warning("location is empty; will default to 'Not Specified'")

        if not job_data.get("description", "").strip():
            result.add_warning("description is empty")

        logger.debug(
            f"Validation result for job '{job_data.get('title', 'unknown')}': {result}"
        )
        return result

    @classmethod
    def validate_job_object(cls, job) -> ValidationResult:
        """
        Validate a :class:`~src.models.job.Job` instance.

        Converts the Job to a dict and delegates to
        :meth:`validate_job_dict`.

        Args:
            job: Job instance to validate

        Returns:
            ValidationResult
        """
        try:
            job_dict = {
                "title": job.title,
                "company": job.company,
                "location": getattr(job, "location", ""),
                "job_type": getattr(job, "job_type", ""),
                "salary_range": getattr(job, "salary_range", ""),
                "description": getattr(job, "description", ""),
                "application_link": job.application_link,
                "source": job.source,
                "date_posted": getattr(job, "date_posted", None),
                "experience_required": getattr(job, "experience_required", None),
            }
            return cls.validate_job_dict(job_dict)
        except AttributeError as exc:
            result = ValidationResult()
            result.add_error("job_object", f"Invalid Job object: {exc}")
            return result

    @classmethod
    def filter_valid_jobs(cls, jobs: list) -> Tuple[list, list]:
        """
        Filter a list of Job objects into valid and invalid groups.

        Args:
            jobs: List of Job objects

        Returns:
            Tuple of (valid_jobs, invalid_jobs)
        """
        valid: list = []
        invalid: list = []

        for job in jobs:
            result = cls.validate_job_object(job)
            if result.is_valid:
                valid.append(job)
            else:
                invalid.append(job)
                logger.warning(
                    f"Invalid job filtered out: "
                    f"'{getattr(job, 'title', 'unknown')}' — "
                    + "; ".join(str(e) for e in result.errors)
                )

        logger.info(
            f"Validation complete: {len(valid)} valid, {len(invalid)} invalid "
            f"out of {len(jobs)} total jobs"
        )
        return valid, invalid
