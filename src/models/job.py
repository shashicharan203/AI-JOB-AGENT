"""
Job data model with validation.
Represents a single job listing with all relevant information.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse


@dataclass
class Job:
    """
    Data class representing a job listing.
    
    Attributes:
        title: Job title/position
        company: Company name
        location: Job location
        job_type: Employment type (Full-time, Part-time, etc.)
        salary_range: Salary range or range string
        description: Job description or summary
        application_link: URL to apply for the job
        source: Source platform (Naukri, RemoteOK, WellFound)
        date_posted: Date when job was posted
        experience_required: Years of experience required
        scraped_at: Timestamp when job was scraped
    """
    
    title: str
    company: str
    location: str
    job_type: str
    salary_range: Optional[str]
    description: str
    application_link: str
    source: str
    date_posted: Optional[str] = None
    experience_required: Optional[str] = None
    scraped_at: datetime = field(default_factory=datetime.now)
    
    def __post_init__(self):
        """Validate job data after initialization."""
        self.validate()
    
    def validate(self) -> bool:
        """
        Validate required fields and format.
        
        Returns:
            True if validation passes
            
        Raises:
            ValueError: If validation fails
        """
        # Check required fields
        if not self.title or not self.title.strip():
            raise ValueError("Job title is required")
        
        if not self.company or not self.company.strip():
            raise ValueError("Company name is required")
        
        if not self.application_link or not self.application_link.strip():
            raise ValueError("Application link is required")
        
        # Validate URL format
        if not self._is_valid_url(self.application_link):
            raise ValueError(f"Invalid URL format: {self.application_link}")
        
        # Validate source
        valid_sources = ["Naukri", "RemoteOK", "WellFound"]
        if self.source not in valid_sources:
            raise ValueError(f"Invalid source. Must be one of: {valid_sources}")
        
        return True
    
    @staticmethod
    def _is_valid_url(url: str) -> bool:
        """
        Check if URL is valid.
        
        Args:
            url: URL string to validate
            
        Returns:
            True if URL is valid
        """
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False
    
    def to_dict(self) -> dict:
        """
        Convert job to dictionary.
        
        Returns:
            Dictionary representation of the job
        """
        return {
            "Job Title": self.title,
            "Company Name": self.company,
            "Location": self.location,
            "Job Type": self.job_type,
            "Salary Range": self.salary_range or "Not Specified",
            "Job Description": self.description,
            "Application Link": self.application_link,
            "Source": self.source,
            "Date Posted": self.date_posted or "Not Specified",
            "Experience Required": self.experience_required or "Not Specified",
        }
    
    def get_unique_id(self) -> str:
        """
        Generate a unique identifier for the job.
        Used for deduplication.
        
        Returns:
            Unique ID based on company, title, and application link
        """
        return f"{self.company}_{self.title}_{self.application_link}".lower()
    
    def __repr__(self) -> str:
        """String representation of the job."""
        return f"Job(title='{self.title}', company='{self.company}', source='{self.source}')"
