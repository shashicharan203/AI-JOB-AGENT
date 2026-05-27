"""
Unit tests for JobCollection model.
"""

import pytest
from src.models.job import Job
from src.models.job_collection import JobCollection


class TestJobCollectionBasics:
    """Test basic JobCollection operations."""
    
    def test_create_empty_collection(self):
        """Test creating an empty collection."""
        collection = JobCollection()
        
        assert len(collection) == 0
        assert collection.jobs == []
    
    def test_add_single_job(self):
        """Test adding a single job."""
        collection = JobCollection()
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
        
        collection.add_job(job)
        
        assert len(collection) == 1
        assert collection.jobs[0] == job
        assert collection.source_counts["Naukri"] == 1
    
    def test_add_multiple_jobs(self):
        """Test adding multiple jobs."""
        collection = JobCollection()
        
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
            title="Data Scientist",
            company="AI Labs",
            location="Mumbai",
            job_type="Full-time",
            salary_range="12-18 LPA",
            description="Work with ML",
            application_link="https://example.com/jobs/456",
            source="RemoteOK"
        )
        
        collection.add_jobs([job1, job2])
        
        assert len(collection) == 2
        assert collection.source_counts["Naukri"] == 1
        assert collection.source_counts["RemoteOK"] == 1
    
    def test_add_invalid_job_raises_error(self):
        """Test that adding non-Job object raises error."""
        collection = JobCollection()
        
        with pytest.raises(TypeError, match="Job must be an instance"):
            collection.add_job({"title": "Software Engineer"})


class TestJobCollectionFiltering:
    """Test JobCollection filtering methods."""
    
    @pytest.fixture
    def sample_collection(self):
        """Create a sample collection with multiple jobs."""
        collection = JobCollection()
        
        jobs_data = [
            ("Software Engineer", "Tech Corp", "Bangalore", "Naukri"),
            ("Data Scientist", "AI Labs", "Mumbai", "RemoteOK"),
            ("Frontend Developer", "Tech Corp", "Bangalore", "WellFound"),
            ("DevOps Engineer", "Cloud Systems", "Remote", "RemoteOK"),
        ]
        
        for title, company, location, source in jobs_data:
            job = Job(
                title=title,
                company=company,
                location=location,
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Test job",
                application_link=f"https://example.com/jobs/{title.replace(' ', '_')}",
                source=source
            )
            collection.add_job(job)
        
        return collection
    
    def test_get_all_jobs(self, sample_collection):
        """Test getting all jobs."""
        jobs = sample_collection.get_jobs()
        
        assert len(jobs) == 4
    
    def test_get_jobs_by_source(self, sample_collection):
        """Test filtering jobs by source."""
        naukri_jobs = sample_collection.get_jobs(source="Naukri")
        remoteok_jobs = sample_collection.get_jobs(source="RemoteOK")
        
        assert len(naukri_jobs) == 1
        assert len(remoteok_jobs) == 2
    
    def test_get_jobs_by_company(self, sample_collection):
        """Test filtering jobs by company."""
        tech_corp_jobs = sample_collection.get_by_company("Tech Corp")
        
        assert len(tech_corp_jobs) == 2
        assert all(job.company == "Tech Corp" for job in tech_corp_jobs)
    
    def test_get_jobs_by_location(self, sample_collection):
        """Test filtering jobs by location."""
        bangalore_jobs = sample_collection.get_by_location("Bangalore")
        remote_jobs = sample_collection.get_by_location("Remote")
        
        assert len(bangalore_jobs) == 2
        assert len(remote_jobs) == 1
    
    def test_get_jobs_by_job_type(self, sample_collection):
        """Test filtering jobs by job type."""
        fulltime_jobs = sample_collection.get_by_job_type("Full-time")
        
        assert len(fulltime_jobs) == 4


class TestJobCollectionDuplicates:
    """Test JobCollection duplicate removal."""
    
    def test_remove_duplicates(self):
        """Test removing duplicate jobs."""
        collection = JobCollection()
        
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
            salary_range="12-18 LPA",  # Different salary
            description="Build great software",
            application_link="https://example.com/jobs/123",  # Same link
            source="RemoteOK"
        )
        
        collection.add_jobs([job1, job2])
        duplicates_removed = collection.remove_duplicates()
        
        assert duplicates_removed == 1
        assert len(collection) == 1


class TestJobCollectionSorting:
    """Test JobCollection sorting methods."""
    
    @pytest.fixture
    def unsorted_collection(self):
        """Create an unsorted collection."""
        collection = JobCollection()
        
        companies = ["Zebra Corp", "Alpha Inc", "Beta Ltd"]
        
        for company in companies:
            job = Job(
                title="Software Engineer",
                company=company,
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link=f"https://example.com/{company}",
                source="Naukri"
            )
            collection.add_job(job)
        
        return collection
    
    def test_sort_by_company(self, unsorted_collection):
        """Test sorting jobs by company."""
        unsorted_collection.sort_by_company()
        
        companies = [job.company for job in unsorted_collection.jobs]
        assert companies == ["Alpha Inc", "Beta Ltd", "Zebra Corp"]
    
    def test_sort_by_location(self):
        """Test sorting jobs by location."""
        collection = JobCollection()
        
        locations = ["Pune", "Bangalore", "Mumbai"]
        
        for i, location in enumerate(locations):
            job = Job(
                title="Software Engineer",
                company=f"Company {i}",
                location=location,
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link=f"https://example.com/{i}",
                source="Naukri"
            )
            collection.add_job(job)
        
        collection.sort_by_location()
        
        sorted_locations = [job.location for job in collection.jobs]
        assert sorted_locations == ["Bangalore", "Mumbai", "Pune"]


class TestJobCollectionSummary:
    """Test JobCollection summary generation."""
    
    def test_get_summary(self):
        """Test generating summary statistics."""
        collection = JobCollection()
        
        jobs_data = [
            ("Software Engineer", "Tech Corp", "Bangalore", "Naukri"),
            ("Data Scientist", "AI Labs", "Mumbai", "RemoteOK"),
            ("Frontend Developer", "Tech Corp", "Bangalore", "WellFound"),
        ]
        
        for title, company, location, source in jobs_data:
            job = Job(
                title=title,
                company=company,
                location=location,
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Test job",
                application_link=f"https://example.com/jobs/{title.replace(' ', '_')}",
                source=source
            )
            collection.add_job(job)
        
        summary = collection.get_summary()
        
        assert summary["total_jobs"] == 3
        assert summary["unique_companies"] == 2
        assert summary["unique_locations"] == 2
        assert summary["source_breakdown"]["Naukri"] == 1
        assert summary["source_breakdown"]["RemoteOK"] == 1


class TestJobCollectionIteration:
    """Test JobCollection iteration and access."""
    
    def test_iteration(self):
        """Test iterating over collection."""
        collection = JobCollection()
        
        for i in range(3):
            job = Job(
                title=f"Engineer {i}",
                company=f"Company {i}",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Test job",
                application_link=f"https://example.com/{i}",
                source="Naukri"
            )
            collection.add_job(job)
        
        count = 0
        for job in collection:
            count += 1
            assert isinstance(job, Job)
        
        assert count == 3
    
    def test_indexing(self):
        """Test indexing into collection."""
        collection = JobCollection()
        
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
        
        collection.add_job(job)
        
        assert collection[0] == job
