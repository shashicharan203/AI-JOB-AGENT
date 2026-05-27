"""
Data cleaning and normalization utilities.
Standardizes job data format across different sources.
"""

import re
from typing import Optional
from src.logger import setup_logger

logger = setup_logger(__name__)


class DataCleaner:
    """Utilities for cleaning and normalizing job data."""
    
    @staticmethod
    def clean_text(text: Optional[str]) -> str:
        """
        Clean and normalize text fields.
        
        Args:
            text: Text to clean
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        # Convert to string if needed
        text = str(text).strip()
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove HTML tags if present
        text = re.sub(r'<[^>]+>', '', text)
        
        # Decode HTML entities
        text = (text
                .replace('&amp;', '&')
                .replace('&lt;', '<')
                .replace('&gt;', '>')
                .replace('&quot;', '"')
                .replace('&#39;', "'")
                .replace('&nbsp;', ' '))
        
        return text.strip()
    
    @staticmethod
    def clean_job_title(title: Optional[str]) -> str:
        """
        Clean and standardize job title.
        
        Args:
            title: Job title to clean
            
        Returns:
            Cleaned job title
        """
        title = DataCleaner.clean_text(title)
        
        # Title case and remove unnecessary punctuation
        title = title.title()
        title = re.sub(r'[\*\[\]]', '', title)
        
        return title.strip()
    
    @staticmethod
    def clean_company_name(company: Optional[str]) -> str:
        """
        Clean and standardize company name.
        
        Args:
            company: Company name to clean
            
        Returns:
            Cleaned company name
        """
        company = DataCleaner.clean_text(company)
        
        # Remove common suffixes (case-insensitive matching)
        company_lower = company.lower()
        suffixes = [' inc.', ' llc', ' ltd.', ' corp.', ' inc', ' ltd', ' corp']
        for suffix in suffixes:
            if company_lower.endswith(suffix):
                company = company[:-len(suffix)]
                break
        
        # Title-case after suffix removal
        company = company.title().strip()
        return company
    
    @staticmethod
    def clean_location(location: Optional[str]) -> str:
        """
        Clean and standardize location.
        
        Args:
            location: Location to clean
            
        Returns:
            Cleaned location
        """
        location = DataCleaner.clean_text(location)
        
        # Standardize common location names
        location_map = {
            'bangalore': 'Bangalore',
            'bengaluru': 'Bangalore',
            'delhi': 'Delhi',
            'ncr': 'NCR',
            'mumbai': 'Mumbai',
            'hyderabad': 'Hyderabad',
            'pune': 'Pune',
            'remote': 'Remote',
            'work from home': 'Remote',
            'wfh': 'Remote',
        }
        
        location_lower = location.lower()
        for key, value in location_map.items():
            if key in location_lower:
                return value
        
        return location.strip()
    
    @staticmethod
    def clean_salary(salary: Optional[str]) -> str:
        """
        Clean and standardize salary information.
        
        Args:
            salary: Salary to clean
            
        Returns:
            Cleaned salary
        """
        if not salary:
            return ""
        
        salary = str(salary).strip()
        
        # Remove common currency symbols and text
        salary = re.sub(r'[₹$€£]', '', salary)
        salary = re.sub(r'(LPA|K|Cr|per month|per year)', '', salary, flags=re.IGNORECASE)
        
        # Clean up the result
        salary = DataCleaner.clean_text(salary)
        
        return salary.strip()
    
    @staticmethod
    def clean_job_type(job_type: Optional[str]) -> str:
        """
        Standardize job type.
        
        Args:
            job_type: Job type to clean
            
        Returns:
            Standardized job type
        """
        if not job_type:
            return "Full-time"
        
        job_type = str(job_type).lower().strip()
        
        # Mapping of variations to standard types
        type_map = {
            'full time': 'Full-time',
            'fulltime': 'Full-time',
            'permanent': 'Full-time',
            'part time': 'Part-time',
            'parttime': 'Part-time',
            'contract': 'Contract',
            'temporary': 'Temporary',
            'temp': 'Temporary',
            'internship': 'Internship',
            'intern': 'Internship',
            'freelance': 'Freelance',
        }
        
        for key, value in type_map.items():
            if key in job_type:
                return value
        
        # Default to Full-time if unknown
        return "Full-time"
    
    @staticmethod
    def clean_experience(experience: Optional[str]) -> str:
        """
        Clean and standardize experience requirement.
        
        Args:
            experience: Experience requirement to clean
            
        Returns:
            Cleaned experience
        """
        if not experience:
            return ""
        
        experience = str(experience).strip()
        
        # Extract numbers (handles ranges like "5-7 years", "3+ years")
        match = re.search(
            r'(\d+[\.\d]*)\s*[-–+to]+\s*(\d+[\.\d]*)\s*(years?|yrs?|y)',
            experience, re.IGNORECASE
        )
        if match:
            low = match.group(1)
            high = match.group(2)
            return f"{low}-{high} Years"

        match = re.search(r'(\d+[\.\d]*)\s*(years?|yrs?|y)', experience, re.IGNORECASE)
        if match:
            years = match.group(1)
            return f"{years} Years"
        
        # Check for fresher/entry level
        if 'fresher' in experience.lower() or 'entry' in experience.lower():
            return "0 Years (Fresher)"
        
        return experience.strip()
    
    @staticmethod
    def clean_url(url: Optional[str]) -> str:
        """
        Clean and validate URL.
        
        Args:
            url: URL to clean
            
        Returns:
            Cleaned URL
        """
        if not url:
            return ""
        
        url = str(url).strip()
        
        # Add protocol if missing
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        return url
    
    @staticmethod
    def clean_job_description(description: Optional[str], max_length: int = 500) -> str:
        """
        Clean job description and limit length.
        
        Args:
            description: Job description to clean
            max_length: Maximum length of description
            
        Returns:
            Cleaned description
        """
        description = DataCleaner.clean_text(description)
        
        if len(description) > max_length:
            description = description[:max_length].rsplit(' ', 1)[0] + '...'
        
        return description
    
    @classmethod
    def clean_job_data(cls, job_data: dict) -> dict:
        """
        Clean entire job data dictionary.
        
        Args:
            job_data: Dictionary with job information
            
        Returns:
            Dictionary with cleaned job data
        """
        try:
            cleaned = {
                'title': cls.clean_job_title(job_data.get('title')),
                'company': cls.clean_company_name(job_data.get('company')),
                'location': cls.clean_location(job_data.get('location')),
                'job_type': cls.clean_job_type(job_data.get('job_type')),
                'salary_range': cls.clean_salary(job_data.get('salary_range')),
                'description': cls.clean_job_description(job_data.get('description')),
                'application_link': cls.clean_url(job_data.get('application_link')),
                'source': job_data.get('source', 'Unknown').strip(),
                'date_posted': cls.clean_text(job_data.get('date_posted')),
                'experience_required': cls.clean_experience(job_data.get('experience_required')),
            }
            return cleaned
        except Exception as e:
            logger.error(f"Error cleaning job data: {e}")
            return job_data
