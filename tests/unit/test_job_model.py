"""
Unit tests for Job model.
"""

import pytest
from src.models.job import Job


class TestJobCreation:
    """Test Job object creation and initialization."""
    
    def test_create_valid_job(self):
        """Test creating a valid job."""
        job = Job(
            title="Software Engineer",
            company="Tech Corp",
            location="Bangalore",
            job_type="Full-time",
            salary_range="10-15 LPA",
            description="Build great software",
            application_link="https://example.com/jobs/123",
            source="Naukri"
        )
        
        assert job.title == "Software Engineer"
        assert job.company == "Tech Corp"
        assert job.source == "Naukri"
    
    def test_create_job_with_optional_fields(self):
        """Test creating a job with optional fields."""
        job = Job(
            title="Data Scientist",
            company="AI Labs",
            location="Mumbai",
            job_type="Full-time",
            salary_range=None,
            description="Work with ML",
            application_link="https://example.com/jobs/456",
            source="RemoteOK",
            date_posted="2024-01-15",
            experience_required="3 Years"
        )
        
        assert job.date_posted == "2024-01-15"
        assert job.experience_required == "3 Years"


class TestJobValidation:
    """Test Job validation."""
    
    def test_validation_fails_without_title(self):
        """Test that validation fails without job title."""
        with pytest.raises(ValueError, match="Job title is required"):
            Job(
                title="",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="https://example.com/jobs/123",
                source="Naukri"
            )
    
    def test_validation_fails_without_company(self):
        """Test that validation fails without company."""
        with pytest.raises(ValueError, match="Company name is required"):
            Job(
                title="Software Engineer",
                company="",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="https://example.com/jobs/123",
                source="Naukri"
            )
    
    def test_validation_fails_without_link(self):
        """Test that validation fails without application link."""
        with pytest.raises(ValueError, match="Application link is required"):
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="",
                source="Naukri"
            )
    
    def test_validation_fails_with_invalid_url(self):
        """Test that validation fails with invalid URL."""
        with pytest.raises(ValueError, match="Invalid URL format"):
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="not-a-valid-url",
                source="Naukri"
            )
    
    def test_validation_fails_with_invalid_source(self):
        """Test that validation fails with invalid source."""
        with pytest.raises(ValueError, match="Invalid source"):
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="https://example.com/jobs/123",
                source="InvalidSource"
            )


class TestJobMethods:
    """Test Job methods."""
    
    @pytest.fixture
    def sample_job(self):
        """Create a sample job for testing."""
        return Job(
            title="Software Engineer",
            company="Tech Corp",
            location="Bangalore",
            job_type="Full-time",
            salary_range="10-15 LPA",
            description="Build great software",
            application_link="https://example.com/jobs/123",
            source="Naukri"
        )
    
    def test_to_dict(self, sample_job):
        """Test converting job to dictionary."""
        job_dict = sample_job.to_dict()
        
        assert job_dict["Job Title"] == "Software Engineer"
        assert job_dict["Company Name"] == "Tech Corp"
        assert job_dict["Source"] == "Naukri"
        assert len(job_dict) == 10
    
    def test_get_unique_id(self, sample_job):
        """Test generating unique job ID."""
        unique_id = sample_job.get_unique_id()
        
        assert isinstance(unique_id, str)
        assert "tech corp" in unique_id.lower()
        assert "software engineer" in unique_id.lower()
    
    def test_get_unique_id_identical_for_same_job(self):
        """Test that identical jobs have the same unique ID."""
        job1 = Job(
            title="Software Engineer",
            company="Tech Corp",
            location="Bangalore",
            job_type="Full-time",
            salary_range="10-15 LPA",
            description="Build great software",
            application_link="https://example.com/jobs/123",
            source="Naukri"
        )
        
        job2 = Job(
            title="Software Engineer",
            company="Tech Corp",
            location="Bangalore",
            job_type="Full-time",
            salary_range="15-20 LPA",  # Different salary
            description="Build great software",
            application_link="https://example.com/jobs/123",
            source="RemoteOK"  # Different source
        )
        
        assert job1.get_unique_id() == job2.get_unique_id()
    
    def test_repr(self, sample_job):
        """Test string representation."""
        repr_str = repr(sample_job)
        
        assert "Software Engineer" in repr_str
        assert "Tech Corp" in repr_str
        assert "Naukri" in repr_str
