"""
Unit tests for JobValidator (Phase 3 data validation).
"""

import pytest
from src.validators.job_validator import (
    JobValidator,
    ValidationResult,
    ValidationError,
)


class TestValidateTitle:
    """Tests for JobValidator.validate_title."""

    def test_valid_title(self):
        ok, err = JobValidator.validate_title("Software Engineer")
        assert ok is True
        assert err is None

    def test_empty_title(self):
        ok, err = JobValidator.validate_title("")
        assert ok is False
        assert "required" in err

    def test_none_title(self):
        ok, err = JobValidator.validate_title(None)
        assert ok is False

    def test_whitespace_only_title(self):
        ok, err = JobValidator.validate_title("   ")
        assert ok is False

    def test_title_no_alpha(self):
        ok, err = JobValidator.validate_title("*** ###")
        assert ok is False
        assert "alphanumeric" in err

    def test_title_too_long(self):
        ok, err = JobValidator.validate_title("A" * 300)
        assert ok is False
        assert "maximum length" in err


class TestValidateCompany:
    """Tests for JobValidator.validate_company."""

    def test_valid_company(self):
        ok, err = JobValidator.validate_company("Google")
        assert ok is True

    def test_empty_company(self):
        ok, err = JobValidator.validate_company("")
        assert ok is False

    def test_none_company(self):
        ok, err = JobValidator.validate_company(None)
        assert ok is False

    def test_company_too_long(self):
        ok, err = JobValidator.validate_company("C" * 300)
        assert ok is False
        assert "maximum length" in err

    def test_company_no_alpha(self):
        ok, err = JobValidator.validate_company("!!!")
        assert ok is False


class TestValidateURL:
    """Tests for JobValidator.validate_url."""

    def test_valid_http_url(self):
        ok, err = JobValidator.validate_url("http://example.com/job/123")
        assert ok is True

    def test_valid_https_url(self):
        ok, err = JobValidator.validate_url("https://example.com/job/123")
        assert ok is True

    def test_empty_url(self):
        ok, err = JobValidator.validate_url("")
        assert ok is False

    def test_none_url(self):
        ok, err = JobValidator.validate_url(None)
        assert ok is False

    def test_invalid_scheme(self):
        ok, err = JobValidator.validate_url("ftp://example.com")
        assert ok is False
        assert "scheme" in err

    def test_missing_scheme(self):
        ok, err = JobValidator.validate_url("example.com/job")
        assert ok is False
        assert "scheme" in err

    def test_no_netloc(self):
        ok, err = JobValidator.validate_url("https://")
        assert ok is False
        assert "netloc" in err or "domain" in err


class TestValidateSource:
    """Tests for JobValidator.validate_source."""

    def test_valid_naukri(self):
        ok, err = JobValidator.validate_source("Naukri")
        assert ok is True

    def test_valid_remoteok(self):
        ok, err = JobValidator.validate_source("RemoteOK")
        assert ok is True

    def test_valid_wellfound(self):
        ok, err = JobValidator.validate_source("WellFound")
        assert ok is True

    def test_invalid_source(self):
        ok, err = JobValidator.validate_source("Indeed")
        assert ok is False
        assert "Invalid source" in err

    def test_empty_source(self):
        ok, err = JobValidator.validate_source("")
        assert ok is False


class TestValidateDate:
    """Tests for JobValidator.validate_date."""

    def test_iso_date(self):
        ok, err = JobValidator.validate_date("2024-01-15")
        assert ok is True

    def test_iso_datetime(self):
        ok, err = JobValidator.validate_date("2024-01-15T10:30:00")
        assert ok is True

    def test_dd_mm_yyyy(self):
        ok, err = JobValidator.validate_date("15/01/2024")
        assert ok is True

    def test_dd_mm_yyyy_hyphen(self):
        ok, err = JobValidator.validate_date("15-01-2024")
        assert ok is True

    def test_relative_days_ago(self):
        ok, err = JobValidator.validate_date("3 days ago")
        assert ok is True

    def test_relative_hours_ago(self):
        ok, err = JobValidator.validate_date("5 hours ago")
        assert ok is True

    def test_today(self):
        ok, err = JobValidator.validate_date("today")
        assert ok is True

    def test_yesterday(self):
        ok, err = JobValidator.validate_date("yesterday")
        assert ok is True

    def test_just_posted(self):
        ok, err = JobValidator.validate_date("just posted")
        assert ok is True

    def test_invalid_date(self):
        ok, err = JobValidator.validate_date("not-a-date")
        assert ok is False
        assert "Unrecognised" in err

    def test_empty_date(self):
        ok, err = JobValidator.validate_date("")
        assert ok is True  # date is optional

    def test_none_date(self):
        ok, err = JobValidator.validate_date(None)
        assert ok is True


class TestSanitizeText:
    """Tests for JobValidator.sanitize_text."""

    def test_basic_trim(self):
        result = JobValidator.sanitize_text("  hello world  ")
        assert result == "hello world"

    def test_collapse_spaces(self):
        result = JobValidator.sanitize_text("hello    world   foo")
        assert result == "hello world foo"

    def test_remove_control_chars(self):
        result = JobValidator.sanitize_text("hello\x00world\x01test")
        assert "\x00" not in result
        assert "\x01" not in result

    def test_newlines_preserved(self):
        result = JobValidator.sanitize_text("line1\n\nline2")
        assert result == "line1\n\nline2"

    def test_excessive_newlines_collapsed(self):
        result = JobValidator.sanitize_text("a\n\n\n\n\nb")
        assert result == "a\n\nb"

    def test_none_text(self):
        assert JobValidator.sanitize_text(None) == ""


class TestCheckTextLength:
    """Tests for JobValidator.check_text_length."""

    def test_within_limit(self):
        ok, err = JobValidator.check_text_length("short", "title", max_length=100)
        assert ok is True

    def test_exceeds_limit(self):
        ok, err = JobValidator.check_text_length("X" * 500, "description", max_length=100)
        assert ok is False
        assert "exceeds" in err

    def test_no_limit_specified(self):
        ok, err = JobValidator.check_text_length("hello", "title")
        assert ok is True

    def test_none_value(self):
        ok, err = JobValidator.check_text_length(None, "title")
        assert ok is True


class TestValidateJobDict:
    """Tests for JobValidator.validate_job_dict."""

    def test_valid_dict(self):
        data = {
            "title": "Software Engineer",
            "company": "Google",
            "application_link": "https://careers.google.com/123",
            "source": "Naukri",
            "location": "Bangalore",
            "description": "Great role",
        }
        result = JobValidator.validate_job_dict(data)
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_missing_title(self):
        data = {
            "company": "Google",
            "application_link": "https://example.com",
            "source": "Naukri",
        }
        result = JobValidator.validate_job_dict(data)
        assert result.is_valid is False
        assert any(e.field == "title" for e in result.errors)

    def test_missing_company(self):
        data = {
            "title": "Engineer",
            "application_link": "https://example.com",
            "source": "Naukri",
        }
        result = JobValidator.validate_job_dict(data)
        assert result.is_valid is False
        assert any(e.field == "company" for e in result.errors)

    def test_missing_url(self):
        data = {
            "title": "Engineer",
            "company": "Google",
            "source": "Naukri",
        }
        result = JobValidator.validate_job_dict(data)
        assert result.is_valid is False
        assert any(e.field == "application_link" for e in result.errors)

    def test_invalid_source(self):
        data = {
            "title": "Engineer",
            "company": "Google",
            "application_link": "https://example.com",
            "source": "BadSource",
        }
        result = JobValidator.validate_job_dict(data)
        assert result.is_valid is False
        assert any(e.field == "source" for e in result.errors)

    def test_warnings_for_missing_fields(self):
        data = {
            "title": "Engineer",
            "company": "Google",
            "application_link": "https://example.com",
            "source": "Naukri",
        }
        result = JobValidator.validate_job_dict(data)
        # Should have warnings for empty location and description
        assert len(result.warnings) >= 1

    def test_not_a_dict(self):
        result = JobValidator.validate_job_dict("not a dict")
        assert result.is_valid is False
        assert any(e.field == "job_data" for e in result.errors)

    def test_bad_date_warning(self):
        data = {
            "title": "Engineer",
            "company": "Google",
            "application_link": "https://example.com",
            "source": "Naukri",
            "date_posted": "not a date",
        }
        result = JobValidator.validate_job_dict(data)
        assert result.is_valid is True  # warnings don't invalidate
        assert any("date_posted" in w for w in result.warnings)


class TestValidateJobObject:
    """Tests for JobValidator.validate_job_object."""

    @pytest.fixture
    def valid_job(self):
        from src.models.job import Job
        return Job(
            title="Engineer",
            company="Google",
            location="Bangalore",
            job_type="Full-time",
            salary_range="10 LPA",
            description="desc",
            application_link="https://example.com",
            source="Naukri",
        )

    def test_valid_job_object(self, valid_job):
        result = JobValidator.validate_job_object(valid_job)
        assert result.is_valid is True

    def test_invalid_job_object(self):
        result = JobValidator.validate_job_object(None)
        assert result.is_valid is False


class TestFilterValidJobs:
    """Tests for JobValidator.filter_valid_jobs."""

    def test_filter_mixed(self):
        from src.models.job import Job

        valid_job = Job(
            title="Engineer",
            company="Google",
            location="Bangalore",
            job_type="Full-time",
            salary_range="10 LPA",
            description="desc",
            application_link="https://example.com/1",
            source="Naukri",
        )
        # Create a job that will be invalid after dict-based validation
        invalid_job = Job(
            title="Engineer",
            company="Google",
            location="Bangalore",
            job_type="Full-time",
            salary_range="10 LPA",
            description="desc",
            application_link="https://example.com/2",
            source="Naukri",
        )
        # Make it invalid by clearing title after creation (post_init bypass)
        object.__setattr__(invalid_job, "title", "")
        object.__setattr__(invalid_job, "company", "")

        valid, invalid = JobValidator.filter_valid_jobs([valid_job, invalid_job])
        assert len(valid) == 1
        assert len(invalid) == 1

    def test_all_valid(self):
        from src.models.job import Job

        j1 = Job(
            title="Engineer", company="Google", location="Bangalore",
            job_type="Full-time", salary_range="10 LPA", description="desc",
            application_link="https://example.com/1", source="Naukri",
        )
        j2 = Job(
            title="Data Sci", company="Meta", location="Remote",
            job_type="Full-time", salary_range="20 LPA", description="desc2",
            application_link="https://example.com/2", source="RemoteOK",
        )

        valid, invalid = JobValidator.filter_valid_jobs([j1, j2])
        assert len(valid) == 2
        assert len(invalid) == 0

    def test_empty_list(self):
        valid, invalid = JobValidator.filter_valid_jobs([])
        assert len(valid) == 0
        assert len(invalid) == 0


class TestValidationResult:
    """Tests for the ValidationResult class."""

    def test_add_error(self):
        result = ValidationResult()
        assert result.is_valid is True

        result.add_error("title", "Title is required")
        assert result.is_valid is False
        assert len(result.errors) == 1
        assert result.errors[0].field == "title"

    def test_add_warning(self):
        result = ValidationResult()
        result.add_warning("Something is off")
        assert result.is_valid is True  # warnings don't invalidate
        assert len(result.warnings) == 1

    def test_bool_cast(self):
        result = ValidationResult()
        assert bool(result) is True

        result.add_error("field", "error")
        assert bool(result) is False

    def test_error_repr(self):
        err = ValidationError("field", "message")
        assert "field" in repr(err)
        assert "message" in repr(err)
        assert "field" in str(err)
        assert "message" in str(err)