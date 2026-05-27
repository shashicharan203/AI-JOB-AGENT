"""
Unit tests for DataCleaner utility.
"""

import pytest
from src.utils.data_cleaner import DataCleaner


class TestDataCleanerTextCleaning:
    """Test text cleaning methods."""
    
    def test_clean_text_basic(self):
        """Test basic text cleaning."""
        text = "  Hello   World  "
        cleaned = DataCleaner.clean_text(text)
        
        assert cleaned == "Hello World"
    
    def test_clean_text_empty(self):
        """Test cleaning empty text."""
        assert DataCleaner.clean_text("") == ""
        assert DataCleaner.clean_text(None) == ""
    
    def test_clean_text_html_tags(self):
        """Test removing HTML tags."""
        text = "<p>Hello <b>World</b></p>"
        cleaned = DataCleaner.clean_text(text)
        
        assert "<" not in cleaned
        assert "Hello World" in cleaned
    
    def test_clean_text_html_entities(self):
        """Test decoding HTML entities."""
        text = "Hello &amp; Goodbye &quot;test&quot;"
        cleaned = DataCleaner.clean_text(text)
        
        assert "&amp;" not in cleaned
        assert "&" in cleaned
        assert '"' in cleaned


class TestJobTitleCleaning:
    """Test job title cleaning."""
    
    def test_clean_job_title_basic(self):
        """Test cleaning basic job title."""
        title = "software engineer"
        cleaned = DataCleaner.clean_job_title(title)
        
        assert cleaned == "Software Engineer"
    
    def test_clean_job_title_with_punctuation(self):
        """Test removing punctuation from job title."""
        title = "*Senior Engineer*"
        cleaned = DataCleaner.clean_job_title(title)
        
        assert "*" not in cleaned
        assert "Senior Engineer" in cleaned


class TestCompanyNameCleaning:
    """Test company name cleaning."""
    
    def test_clean_company_name_basic(self):
        """Test cleaning basic company name."""
        company = "tech corp inc."
        cleaned = DataCleaner.clean_company_name(company)
        
        assert "inc" not in cleaned.lower()
    
    def test_clean_company_name_with_suffix(self):
        """Test removing company suffixes."""
        companies = [
            ("Microsoft Inc.", "Microsoft"),
            ("Google LLC", "Google"),
            ("Apple Ltd", "Apple"),
        ]
        
        for company, expected in companies:
            cleaned = DataCleaner.clean_company_name(company)
            assert cleaned == expected


class TestLocationCleaning:
    """Test location cleaning."""
    
    def test_clean_location_standardization(self):
        """Test location standardization."""
        locations = {
            "bangalore": "Bangalore",
            "bengaluru": "Bangalore",
            "delhi": "Delhi",
            "mumbai": "Mumbai",
            "remote": "Remote",
            "work from home": "Remote",
        }
        
        for input_loc, expected in locations.items():
            cleaned = DataCleaner.clean_location(input_loc)
            assert cleaned == expected


class TestSalaryCleaning:
    """Test salary cleaning."""
    
    def test_clean_salary_remove_currency(self):
        """Test removing currency symbols."""
        salary = "₹10 LPA - ₹15 LPA"
        cleaned = DataCleaner.clean_salary(salary)
        
        assert "₹" not in cleaned
        assert "10" in cleaned
        assert "15" in cleaned
    
    def test_clean_salary_remove_units(self):
        """Test removing salary units."""
        salary = "10K - 15K per month"
        cleaned = DataCleaner.clean_salary(salary)
        
        assert "LPA" not in cleaned.upper()
        assert "per month" not in cleaned.lower()


class TestJobTypeCleaning:
    """Test job type standardization."""
    
    def test_clean_job_type_standardization(self):
        """Test job type standardization."""
        job_types = {
            "full time": "Full-time",
            "fulltime": "Full-time",
            "part time": "Part-time",
            "parttime": "Part-time",
            "contract": "Contract",
            "internship": "Internship",
        }
        
        for input_type, expected in job_types.items():
            cleaned = DataCleaner.clean_job_type(input_type)
            assert cleaned == expected
    
    def test_clean_job_type_default(self):
        """Test default job type."""
        cleaned = DataCleaner.clean_job_type("unknown type")
        
        assert cleaned == "Full-time"


class TestExperienceCleaning:
    """Test experience requirement cleaning."""
    
    def test_clean_experience_years(self):
        """Test extracting years from experience requirement."""
        experiences = {
            "3 years experience": "3 Years",
            "5-7 years": "5-7 Years",
            "fresher": "0 Years (Fresher)",
            "entry level": "0 Years (Fresher)",
        }
        
        for input_exp, expected in experiences.items():
            cleaned = DataCleaner.clean_experience(input_exp)
            assert expected in cleaned or cleaned == expected


class TestURLCleaning:
    """Test URL cleaning."""
    
    def test_clean_url_add_protocol(self):
        """Test adding protocol to URL."""
        url = "example.com/jobs/123"
        cleaned = DataCleaner.clean_url(url)
        
        assert cleaned.startswith("https://")
    
    def test_clean_url_preserve_protocol(self):
        """Test preserving existing protocol."""
        url = "https://example.com/jobs/123"
        cleaned = DataCleaner.clean_url(url)
        
        assert cleaned == url


class TestJobDescriptionCleaning:
    """Test job description cleaning."""
    
    def test_clean_job_description_basic(self):
        """Test cleaning basic job description."""
        description = "<p>Build great <b>software</b> products</p>"
        cleaned = DataCleaner.clean_job_description(description)
        
        assert "<" not in cleaned
        assert "Build great" in cleaned
    
    def test_clean_job_description_length_limit(self):
        """Test limiting description length."""
        description = "A" * 1000
        cleaned = DataCleaner.clean_job_description(description, max_length=100)
        
        assert len(cleaned) <= 110  # Slightly more due to "..."


class TestCompleteJobDataCleaning:
    """Test complete job data cleaning."""
    
    def test_clean_job_data_complete(self):
        """Test cleaning entire job data dictionary."""
        job_data = {
            "title": "senior software engineer",
            "company": "tech corp inc.",
            "location": "bangalore",
            "job_type": "full-time",
            "salary_range": "₹20-25 LPA",
            "description": "<p>Build software</p>",
            "application_link": "example.com/jobs/123",
            "source": "Naukri",
            "date_posted": "2024-01-15",
            "experience_required": "5 years",
        }
        
        cleaned = DataCleaner.clean_job_data(job_data)
        
        assert cleaned["title"] == "Senior Software Engineer"
        assert "Inc" not in cleaned["company"]
        assert cleaned["location"] == "Bangalore"
        assert cleaned["job_type"] == "Full-time"
        assert "₹" not in cleaned["salary_range"]
        assert "<" not in cleaned["description"]
        assert cleaned["application_link"].startswith("https://")
        assert "5" in cleaned["experience_required"]
    
    def test_clean_job_data_with_missing_fields(self):
        """Test cleaning job data with missing optional fields."""
        job_data = {
            "title": "software engineer",
            "company": "tech corp",
            "location": "bangalore",
            "job_type": "full-time",
            "salary_range": None,
            "description": "Build software",
            "application_link": "example.com/jobs/123",
            "source": "Naukri",
        }
        
        cleaned = DataCleaner.clean_job_data(job_data)
        
        assert "title" in cleaned
        assert cleaned["salary_range"] == ""
        assert cleaned["date_posted"] == ""
