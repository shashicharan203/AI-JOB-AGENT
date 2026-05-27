"""
Unit tests for JobNormalizer (Phase 3 data normalization).
"""

import pytest
from datetime import datetime, timezone
from src.processors.normalizer import JobNormalizer
from src.models.job import Job


class TestNormalizeTitle:
    """Tests for JobNormalizer.normalize_title."""

    def test_basic_title(self):
        assert JobNormalizer.normalize_title("Software Engineer") == "Software Engineer"

    def test_remove_noise_words(self):
        result = JobNormalizer.normalize_title("Hiring - Software Engineer - Urgent")
        assert "Hiring" not in result
        assert "Software Engineer" in result

    def test_alias_sde(self):
        assert JobNormalizer.normalize_title("SDE") == "Software Development Engineer"

    def test_alias_sde1(self):
        assert JobNormalizer.normalize_title("SDE1") == "Software Development Engineer I"

    def test_alias_fullstack(self):
        assert JobNormalizer.normalize_title("Full Stack Developer") == "Full Stack Developer"

    def test_alias_backend(self):
        assert JobNormalizer.normalize_title("Backend Developer") == "Backend Developer"

    def test_empty_title(self):
        assert JobNormalizer.normalize_title("") == "Not Specified"

    def test_none_title(self):
        assert JobNormalizer.normalize_title(None) == "Not Specified"

    def test_strip_html(self):
        result = JobNormalizer.normalize_title("<b>Software Engineer</b>")
        assert "<b>" not in result
        assert "Software Engineer" in result

    def test_remove_special_chars(self):
        result = JobNormalizer.normalize_title("Software Engineer *")
        assert "*" not in result


class TestNormalizeLocation:
    """Tests for JobNormalizer.normalize_location."""

    def test_basic_location(self):
        assert JobNormalizer.normalize_location("Bangalore") == "Bangalore"

    def test_remote_variant(self):
        assert JobNormalizer.normalize_location("Remote") == "Remote"

    def test_work_from_home(self):
        assert JobNormalizer.normalize_location("Work from home") == "Remote"

    def test_wfh(self):
        assert JobNormalizer.normalize_location("WFH") == "Remote"

    def test_alias_bengaluru(self):
        assert JobNormalizer.normalize_location("Bengaluru") == "Bangalore"

    def test_alias_gurgaon(self):
        assert JobNormalizer.normalize_location("Gurgaon") == "Gurugram"

    def test_alias_mumbai(self):
        assert JobNormalizer.normalize_location("Mumbai") == "Mumbai"

    def test_empty_location(self):
        assert JobNormalizer.normalize_location("") == "Not Specified"

    def test_none_location(self):
        assert JobNormalizer.normalize_location(None) == "Not Specified"

    def test_fallback_title_case(self):
        result = JobNormalizer.normalize_location("some unknown place")
        assert result == "Some Unknown Place"


class TestNormalizeSalary:
    """Tests for JobNormalizer.normalize_salary."""

    def test_none(self):
        assert JobNormalizer.normalize_salary(None) == "Not Disclosed"

    def test_empty(self):
        assert JobNormalizer.normalize_salary("") == "Not Disclosed"

    def test_not_disclosed(self):
        assert JobNormalizer.normalize_salary("Not disclosed") == "Not Disclosed"

    def test_confidential(self):
        assert JobNormalizer.normalize_salary("confidential") == "Not Disclosed"

    def test_negotiable(self):
        assert JobNormalizer.normalize_salary("Negotiable") == "Not Disclosed"

    def test_inr_range_lpa(self):
        result = JobNormalizer.normalize_salary("5-10 LPA")
        assert "5" in result
        assert "10" in result
        assert "LPA" in result

    def test_usd_range(self):
        result = JobNormalizer.normalize_salary("$80k-$100k")
        assert "USD" in result
        assert "K" in result

    def test_single_value(self):
        result = JobNormalizer.normalize_salary("₹15 LPA")
        assert "INR" in result
        assert "LPA" in result

    def test_single_value_k(self):
        result = JobNormalizer.normalize_salary("$120k")
        assert "USD" in result
        assert "K" in result


class TestNormalizeJobType:
    """Tests for JobNormalizer.normalize_job_type."""

    def test_full_time(self):
        assert JobNormalizer.normalize_job_type("Full-time") == "Full-time"

    def test_part_time(self):
        assert JobNormalizer.normalize_job_type("Part-time") == "Part-time"

    def test_contract(self):
        assert JobNormalizer.normalize_job_type("Contract") == "Contract"

    def test_internship(self):
        assert JobNormalizer.normalize_job_type("Internship") == "Internship"

    def test_freelance(self):
        assert JobNormalizer.normalize_job_type("Freelance") == "Freelance"

    def test_variation_permanent(self):
        assert JobNormalizer.normalize_job_type("Permanent") == "Full-time"

    def test_variation_temporary(self):
        assert JobNormalizer.normalize_job_type("Temp") == "Temporary"

    def test_empty_default(self):
        assert JobNormalizer.normalize_job_type("") == "Full-time"

    def test_none_default(self):
        assert JobNormalizer.normalize_job_type(None) == "Full-time"


class TestNormalizeDate:
    """Tests for JobNormalizer.normalize_date."""

    def test_iso_date_pass_through(self):
        assert JobNormalizer.normalize_date("2024-01-15") == "2024-01-15"

    def test_iso_datetime(self):
        result = JobNormalizer.normalize_date("2024-01-15T10:30:00")
        assert result == "2024-01-15"

    def test_today(self):
        today = datetime.now(timezone.utc).date().isoformat()
        assert JobNormalizer.normalize_date("today") == today

    def test_yesterday(self):
        from datetime import timedelta
        yesterday = (datetime.now(timezone.utc).date() - timedelta(days=1)).isoformat()
        assert JobNormalizer.normalize_date("yesterday") == yesterday

    def test_just_posted(self):
        today = datetime.now(timezone.utc).date().isoformat()
        assert JobNormalizer.normalize_date("just posted") == today

    def test_days_ago(self):
        from datetime import timedelta
        expected = (datetime.now(timezone.utc).date() - timedelta(days=3)).isoformat()
        assert JobNormalizer.normalize_date("3 days ago") == expected

    def test_hours_ago(self):
        today = datetime.now(timezone.utc).date().isoformat()
        assert JobNormalizer.normalize_date("5 hours ago") == today

    def test_weeks_ago(self):
        from datetime import timedelta
        expected = (datetime.now(timezone.utc).date() - timedelta(weeks=2)).isoformat()
        assert JobNormalizer.normalize_date("2 weeks ago") == expected

    def test_dd_mm_yyyy(self):
        assert JobNormalizer.normalize_date("15/01/2024") == "2024-01-15"

    def test_dd_month_yyyy(self):
        assert JobNormalizer.normalize_date("15 Jan 2024") == "2024-01-15"

    def test_bd_format(self):
        result = JobNormalizer.normalize_date("January 15, 2024")
        assert result is not None

    def test_none_date(self):
        assert JobNormalizer.normalize_date(None) is None

    def test_empty_date(self):
        assert JobNormalizer.normalize_date("") is None


class TestNormalizeCompany:
    """Tests for JobNormalizer.normalize_company."""

    def test_basic(self):
        assert JobNormalizer.normalize_company("Tech Corp") == "Tech Corp"

    def test_title_case(self):
        assert JobNormalizer.normalize_company("google") == "Google"

    def test_strip_html(self):
        result = JobNormalizer.normalize_company("<b>Google</b>")
        assert "<b>" not in result

    def test_empty(self):
        assert JobNormalizer.normalize_company("") == "Unknown Company"

    def test_none(self):
        assert JobNormalizer.normalize_company(None) == "Unknown Company"


class TestNormalizeJob:
    """Tests for JobNormalizer.normalize_job on full Job objects."""

    @pytest.fixture
    def sample_job(self):
        return Job(
            title="Hiring - SDE - Urgent",
            company="  google  ",
            location="bengaluru",
            job_type="permanent",
            salary_range="₹10-15 LPA",
            description="Great role at a top company",
            application_link="https://example.com/job/1",
            source="Naukri",
            date_posted="3 days ago",
            experience_required=None,
        )

    def test_normalize_job_returns_same_object(self, sample_job):
        result = JobNormalizer.normalize_job(sample_job)
        assert result is sample_job

    def test_normalize_job_title(self, sample_job):
        JobNormalizer.normalize_job(sample_job)
        assert "SDE" in sample_job.title or "Software" in sample_job.title

    def test_normalize_job_company(self, sample_job):
        JobNormalizer.normalize_job(sample_job)
        assert sample_job.company == "Google"

    def test_normalize_job_type(self, sample_job):
        JobNormalizer.normalize_job(sample_job)
        assert sample_job.job_type == "Full-time"

    def test_normalize_job_salary(self, sample_job):
        JobNormalizer.normalize_job(sample_job)
        assert "INR" in sample_job.salary_range

    def test_normalize_job_location(self, sample_job):
        JobNormalizer.normalize_job(sample_job)
        assert sample_job.location == "Bangalore"

    def test_normalize_jobs_list(self, sample_job):
        j2 = Job(
            title="Data Scientist",
            company="Meta",
            location="Remote",
            job_type="Full-time",
            salary_range=None,
            description="desc",
            application_link="https://example.com/job/2",
            source="RemoteOK",
        )
        result = JobNormalizer.normalize_jobs([sample_job, j2])
        assert len(result) == 2


class TestNormalizeJobDict:
    """Tests for JobNormalizer.normalize_job_dict."""

    def test_normalize_dict(self):
        data = {
            "title": "Hiring - SDE1",
            "company": "  google  ",
            "location": "bengaluru",
            "job_type": "permanent",
            "salary_range": "₹10 LPA",
            "description": "desc",
            "application_link": "https://example.com",
            "source": "Naukri",
        }
        result = JobNormalizer.normalize_job_dict(data)
        assert result["title"] == "Software Development Engineer I"
        assert result["company"] == "Google"
        assert result["location"] == "Bangalore"
        assert result["job_type"] == "Full-time"

    def test_preserve_other_fields(self):
        data = {
            "title": "Engineer",
            "company": "Google",
            "custom_field": "xyz",
        }
        result = JobNormalizer.normalize_job_dict(data)
        assert result["custom_field"] == "xyz"