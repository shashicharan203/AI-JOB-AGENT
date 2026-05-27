"""
Unit tests for CSVExporter utility.
"""

import pytest
import os
from pathlib import Path
from src.models.job import Job
from src.models.job_collection import JobCollection
from src.exporters.csv_exporter import CSVExporter
from config.config import OUTPUT_DIR


class TestCSVExporterFilename:
    """Test CSV filename generation."""
    
    def test_generate_filename_with_timestamp(self):
        """Test generating filename with timestamp."""
        filename = CSVExporter._generate_filename("Software Engineer", None)
        
        assert "jobs_" in filename
        assert "Software_Engineer" in filename
        assert ".csv" in filename
        assert "_" in filename  # Timestamp separator
    
    def test_generate_filename_basic(self):
        """Test generating filename without timestamp."""
        from datetime import datetime
        # Pass a fixed timestamp to get deterministic output
        fixed_ts = datetime(2024, 1, 15, 10, 30, 0)
        filename = CSVExporter._generate_filename("Software Engineer", fixed_ts)
        
        assert "jobs_Software_Engineer_20240115_103000.csv" == filename
    
    def test_generate_filename_special_characters(self):
        """Test filename generation with special characters."""
        filename = CSVExporter._generate_filename("C++ Developer/Engineer")
        
        assert ".csv" in filename
        assert "C" in filename
        assert "Developer" in filename


class TestJobExport:
    """Test exporting individual jobs."""
    
    @pytest.fixture
    def sample_jobs(self):
        """Create sample jobs for testing."""
        return [
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="https://example.com/jobs/123",
                source="Naukri"
            ),
            Job(
                title="Data Scientist",
                company="AI Labs",
                location="Mumbai",
                job_type="Full-time",
                salary_range="12-18 LPA",
                description="Work with ML",
                application_link="https://example.com/jobs/456",
                source="RemoteOK"
            ),
        ]
    
    def test_export_jobs_creates_file(self, sample_jobs, tmp_path):
        """Test that exporting creates a file."""
        output_dir = Path(tmp_path)
        filepath = CSVExporter.export_jobs(
            sample_jobs,
            output_dir=output_dir,
            filename="test_jobs.csv",
            job_title="Software Engineer"
        )
        
        assert filepath.exists()
        assert filepath.name == "test_jobs.csv"
    
    def test_export_jobs_content(self, sample_jobs, tmp_path):
        """Test that exported file has correct content."""
        output_dir = Path(tmp_path)
        filepath = CSVExporter.export_jobs(
            sample_jobs,
            output_dir=output_dir,
            filename="test_jobs.csv",
            job_title="Software Engineer"
        )
        
        # Read and verify content
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        assert "Software Engineer" in content
        assert "Data Scientist" in content
        assert "Tech Corp" in content
        assert "AI Labs" in content
    
    def test_export_jobs_csv_format(self, sample_jobs, tmp_path):
        """Test that exported file is valid CSV."""
        import csv
        
        output_dir = Path(tmp_path)
        filepath = CSVExporter.export_jobs(
            sample_jobs,
            output_dir=output_dir,
            filename="test_jobs.csv",
            job_title="Software Engineer"
        )
        
        # Verify CSV format
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        assert len(rows) == 2
        assert rows[0]["Job Title"] == "Software Engineer"
        assert rows[1]["Job Title"] == "Data Scientist"


class TestCollectionExport:
    """Test exporting job collections."""
    
    @pytest.fixture
    def sample_collection(self):
        """Create a sample job collection."""
        collection = JobCollection()
        
        jobs_data = [
            ("Software Engineer", "Tech Corp", "Bangalore", "Naukri"),
            ("Data Scientist", "AI Labs", "Mumbai", "RemoteOK"),
            ("Frontend Developer", "Web Corp", "Bangalore", "WellFound"),
        ]
        
        for title, company, location, source in jobs_data:
            job = Job(
                title=title,
                company=company,
                location=location,
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Test job",
                application_link=f"https://example.com/{title.replace(' ', '_')}",
                source=source
            )
            collection.add_job(job)
        
        return collection
    
    def test_export_collection(self, sample_collection, tmp_path):
        """Test exporting a job collection."""
        output_dir = Path(tmp_path)
        filepath = CSVExporter.export_collection(
            sample_collection,
            output_dir=output_dir,
            filename="collection_test.csv",
            job_title="test"
        )
        
        assert filepath.exists()
        
        # Verify content
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        assert len(lines) == 4  # Header + 3 jobs


class TestPandasExport:
    """Test exporting using pandas."""
    
    @pytest.fixture
    def sample_jobs(self):
        """Create sample jobs."""
        return [
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="https://example.com/jobs/123",
                source="Naukri"
            ),
            Job(
                title="Data Scientist",
                company="AI Labs",
                location="Mumbai",
                job_type="Full-time",
                salary_range="12-18 LPA",
                description="Work with ML",
                application_link="https://example.com/jobs/456",
                source="RemoteOK"
            ),
        ]
    
    def test_export_with_pandas(self, sample_jobs, tmp_path):
        """Test exporting using pandas."""
        output_dir = Path(tmp_path)
        filepath = CSVExporter.export_with_pandas(
            sample_jobs,
            output_dir=output_dir,
            filename="pandas_test.csv",
            job_title="Software Engineer"
        )
        
        assert filepath.exists()
        
        # Verify with pandas
        import pandas as pd
        df = pd.read_csv(filepath)
        
        assert len(df) == 2
        assert "Software Engineer" in df["Job Title"].values


class TestCSVAppend:
    """Test appending to existing CSV."""
    
    def test_append_to_new_file(self, tmp_path):
        """Test appending to a new CSV file."""
        jobs = [
            Job(
                title="Software Engineer",
                company="Tech Corp",
                location="Bangalore",
                job_type="Full-time",
                salary_range="10-15 LPA",
                description="Build great software",
                application_link="https://example.com/jobs/123",
                source="Naukri"
            ),
        ]
        
        filepath = Path(tmp_path) / "test_append.csv"
        CSVExporter.append_to_csv(jobs, filepath)
        
        assert filepath.exists()
        
        with open(filepath, 'r') as f:
            lines = f.readlines()
        
        assert len(lines) == 2  # Header + 1 job
    
    def test_append_to_existing_file(self, tmp_path):
        """Test appending to an existing CSV file."""
        filepath = Path(tmp_path) / "test_append.csv"
        
        # Create initial file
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
        CSVExporter.append_to_csv([job1], filepath)
        
        # Append more jobs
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
        CSVExporter.append_to_csv([job2], filepath)
        
        # Verify both jobs are present
        with open(filepath, 'r') as f:
            lines = f.readlines()
        
        assert len(lines) == 3  # Header + 2 jobs


class TestExportWithSummary:
    """Test exporting with summary."""
    
    def test_export_with_summary(self, tmp_path):
        """Test exporting collection with summary."""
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
        
        output_dir = Path(tmp_path)
        summary = CSVExporter.export_with_summary(
            collection,
            output_dir=output_dir,
            job_title="test"
        )
        
        assert summary["total_jobs"] == 3
        assert "csv_file" in summary
        assert "export_timestamp" in summary
