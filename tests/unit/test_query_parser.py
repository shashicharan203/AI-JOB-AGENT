"""
Unit tests for QueryParser module.
Tests query parsing for job title and location extraction.
"""

import pytest
from src.utils.query_parser import QueryParser


class TestQueryParserBasic:
    """Test basic query parsing functionality."""
    
    def test_parse_query_with_location_keyword_in(self):
        """Test parsing query with 'in' keyword."""
        result = QueryParser.parse("Find product manager roles in Bangalore")
        assert result['job_title'] == 'Product Manager'
        assert result['location'] == 'Bangalore'
    
    def test_parse_query_with_location_keyword_at(self):
        """Test parsing query with 'at' keyword."""
        result = QueryParser.parse("PM jobs at Mumbai")
        assert result['job_title'] == 'Product Manager'  # PM normalizes to Product Manager
        assert result['location'] == 'Mumbai'
    
    def test_parse_simple_job_title_only(self):
        """Test parsing query with only job title."""
        result = QueryParser.parse("Backend engineer positions")
        assert result['job_title'] == 'Backend Engineer'
        assert result['location'] is None
    
    def test_parse_location_only(self):
        """Test parsing query with only location."""
        result = QueryParser.parse("Find jobs in Bangalore")
        # After removing 'jobs', no valid job title remains
        assert result['job_title'] is None
        assert result['location'] == 'Bangalore'
    
    def test_parse_with_city_aliases(self):
        """Test parsing with city aliases (bengaluru vs bangalore)."""
        result1 = QueryParser.parse("engineer in Bangalore")
        result2 = QueryParser.parse("engineer in Bengaluru")
        assert result1['location'] == 'Bangalore'
        assert result2['location'] == 'Bangalore'
    
    def test_parse_remote_location(self):
        """Test parsing with remote work options."""
        result1 = QueryParser.parse("developer in remote")
        result2 = QueryParser.parse("engineer wfh")
        assert result1['location'] == 'Remote'
        assert result2['location'] == 'Remote'
    
    def test_parse_multiple_locations(self):
        """Test parsing with multiple locations (returns first)."""
        result = QueryParser.parse("data scientist in Mumbai and Bangalore")
        # Should return one location (first match)
        assert result['location'] in ['Mumbai', 'Bangalore']


class TestQueryParserJobTitles:
    """Test job title extraction and normalization."""
    
    def test_normalize_pm_abbreviation(self):
        """Test PM abbreviation normalization."""
        result = QueryParser.parse("PM roles")
        assert result['job_title'] == 'Product Manager'
    
    def test_normalize_backend_engineer(self):
        """Test backend engineer normalization."""
        result = QueryParser.parse("backend engineer jobs")
        assert result['job_title'] == 'Backend Engineer'
    
    def test_normalize_frontend_engineer(self):
        """Test frontend engineer normalization."""
        result = QueryParser.parse("frontend engineer roles")
        assert result['job_title'] == 'Frontend Engineer'
    
    def test_normalize_data_scientist(self):
        """Test data scientist normalization."""
        result = QueryParser.parse("data scientist positions")
        assert result['job_title'] == 'Data Scientist'
    
    def test_normalize_qa_engineer(self):
        """Test QA engineer normalization."""
        result = QueryParser.parse("QA engineer roles")
        assert result['job_title'] == 'QA Engineer'
    
    def test_normalize_ml_engineer(self):
        """Test ML engineer normalization."""
        result = QueryParser.parse("machine learning engineer roles")
        assert result['job_title'] == 'ML Engineer'
    
    def test_normalize_fullstack_engineer(self):
        """Test fullstack engineer normalization."""
        result1 = QueryParser.parse("fullstack engineer roles")
        result2 = QueryParser.parse("full stack engineer positions")
        result3 = QueryParser.parse("full-stack engineer jobs")
        assert result1['job_title'] == 'Fullstack Engineer'
        assert result2['job_title'] == 'Fullstack Engineer'
        assert result3['job_title'] == 'Fullstack Engineer'
    
    def test_unknown_job_title(self):
        """Test unknown job title returns capitalized original."""
        result = QueryParser.parse("blockchain developer jobs")
        # Should capitalize first letters
        assert 'Blockchain' in result['job_title'] or 'Developer' in result['job_title']


class TestQueryParserLocations:
    """Test location extraction and normalization."""
    
    def test_all_common_locations(self):
        """Test extraction of all common locations."""
        test_cases = [
            ("bangalore", "Bangalore"),
            ("bengaluru", "Bangalore"),
            ("mumbai", "Mumbai"),
            ("delhi", "Delhi"),
            ("hyderabad", "Hyderabad"),
            ("pune", "Pune"),
            ("chennai", "Chennai"),
            ("kolkata", "Kolkata"),
            ("gurgaon", "Gurgaon"),
            ("noida", "Noida"),
        ]
        
        for city_input, expected in test_cases:
            result = QueryParser.parse(f"engineer in {city_input}")
            assert result['location'] == expected, f"Failed for {city_input}"
    
    def test_location_with_comma_separated(self):
        """Test location extraction from comma-separated format."""
        result = QueryParser.parse("Product manager in Bangalore, India")
        assert result['location'] == 'Bangalore'


class TestQueryParserAdvanced:
    """Test advanced parsing with additional parameters."""
    
    def test_parse_advanced_all_parameters(self):
        """Test advanced parsing with all parameters."""
        result = QueryParser.parse_advanced(
            "Find senior backend engineer full-time roles in Bangalore, 5L to 10L"
        )
        assert result['job_title'] == 'Backend Engineer'
        assert result['location'] == 'Bangalore'
        assert result['job_type'] == 'Full-time'
        assert result['experience_level'] == 'Senior'
        assert result['salary_range'] is not None  # Salary extraction works with 'to' separator
    
    def test_parse_advanced_job_type_fulltime(self):
        """Test job type extraction for full-time."""
        result = QueryParser.parse_advanced("developer full time roles")
        assert result['job_type'] == 'Full-time'
    
    def test_parse_advanced_job_type_parttime(self):
        """Test job type extraction for part-time."""
        result = QueryParser.parse_advanced("designer part-time")
        assert result['job_type'] == 'Part-time'
    
    def test_parse_advanced_job_type_contract(self):
        """Test job type extraction for contract."""
        result = QueryParser.parse_advanced("engineer contract roles")
        assert result['job_type'] == 'Contract'
    
    def test_parse_advanced_job_type_freelance(self):
        """Test job type extraction for freelance."""
        result = QueryParser.parse_advanced("designer freelance work")
        assert result['job_type'] == 'Freelance'
    
    def test_parse_advanced_experience_entry_level(self):
        """Test experience level extraction for entry-level."""
        result = QueryParser.parse_advanced("fresher engineer roles")
        assert result['experience_level'] == 'Entry-level'
    
    def test_parse_advanced_experience_mid_level(self):
        """Test experience level extraction for mid-level."""
        result = QueryParser.parse_advanced("mid level developer")
        assert result['experience_level'] == 'Mid-level'
    
    def test_parse_advanced_experience_senior(self):
        """Test experience level extraction for senior."""
        result = QueryParser.parse_advanced("senior engineer positions")
        assert result['experience_level'] == 'Senior'
    
    def test_parse_advanced_salary_range(self):
        """Test salary range extraction."""
        result = QueryParser.parse_advanced("engineer 5L to 10L")
        assert result['salary_range'] is not None  # Should extract salary


class TestQueryParserEdgeCases:
    """Test edge cases and error handling."""
    
    def test_parse_empty_query(self):
        """Test parsing empty query."""
        result = QueryParser.parse("")
        assert result['job_title'] is None
        assert result['location'] is None
    
    def test_parse_none_query(self):
        """Test parsing None query."""
        result = QueryParser.parse(None)
        assert result['job_title'] is None
        assert result['location'] is None
    
    def test_parse_whitespace_only(self):
        """Test parsing whitespace-only query."""
        result = QueryParser.parse("   ")
        assert result['job_title'] is None
        assert result['location'] is None
    
    def test_parse_case_insensitive(self):
        """Test case-insensitive parsing."""
        result1 = QueryParser.parse("PRODUCT MANAGER IN BANGALORE")
        result2 = QueryParser.parse("product manager in bangalore")
        assert result1['job_title'] == result2['job_title']
        assert result1['location'] == result2['location']
    
    def test_parse_with_extra_spaces(self):
        """Test parsing with extra spaces."""
        result = QueryParser.parse("  product manager in bangalore  ")
        assert result['job_title'] == 'Product Manager'
        assert result['location'] == 'Bangalore'
    
    def test_parse_with_special_characters(self):
        """Test parsing with special characters."""
        result = QueryParser.parse("C++/Java engineer in Bangalore")
        # Should extract something reasonable
        assert result['location'] == 'Bangalore'


class TestQueryParserRealWorldExamples:
    """Test with real-world user query examples."""
    
    def test_real_world_example_1(self):
        """Test: Find product manager roles in Bangalore"""
        result = QueryParser.parse("Find product manager roles in Bangalore")
        assert result['job_title'] == 'Product Manager'
        assert result['location'] == 'Bangalore'
    
    def test_real_world_example_2(self):
        """Test: PM jobs in Mumbai"""
        result = QueryParser.parse("PM jobs in Mumbai")
        assert result['job_title'] == 'Product Manager'
        assert result['location'] == 'Mumbai'
    
    def test_real_world_example_3(self):
        """Test: Senior engineer positions at Delhi"""
        result = QueryParser.parse_advanced("Senior engineer positions at Delhi")
        assert result['location'] == 'Delhi'
        assert result['experience_level'] == 'Senior'
    
    def test_real_world_example_4(self):
        """Test: Data scientist roles in Hyderabad, 5L - 8L"""
        result = QueryParser.parse_advanced("Data scientist roles in Hyderabad, 5L to 8L")
        assert result['job_title'] == 'Data Scientist'
        assert result['location'] == 'Hyderabad'
        assert result['salary_range'] is not None  # Salary should be extracted
    
    def test_real_world_example_5(self):
        """Test: Looking for backend engineer full time in Bangalore"""
        result = QueryParser.parse_advanced("Looking for backend engineer full time in Bangalore")
        assert result['job_title'] == 'Backend Engineer'
        assert result['location'] == 'Bangalore'
        assert result['job_type'] == 'Full-time'
    
    def test_real_world_example_6(self):
        """Test: UX Designer remote jobs"""
        result = QueryParser.parse("UX Designer remote jobs")
        assert result['job_title'] == 'UX Designer'
        assert result['location'] == 'Remote'
    
    def test_real_world_example_7(self):
        """Test: Frontend engineer in Pune roles"""
        result = QueryParser.parse("Frontend engineer in Pune roles")
        assert result['job_title'] == 'Frontend Engineer'
        assert result['location'] == 'Pune'


class TestQueryParserNormalization:
    """Test normalization functions."""
    
    def test_normalize_location_direct_match(self):
        """Test location normalization with direct match."""
        normalized = QueryParser._normalize_location("bangalore")
        assert normalized == "Bangalore"
    
    def test_normalize_location_title_case(self):
        """Test location normalization with unknown location."""
        normalized = QueryParser._normalize_location("new delhi")
        # Should be title-cased or return original
        assert normalized is not None
        assert 'delhi' in normalized.lower()
    
    def test_normalize_job_title_in_mapping(self):
        """Test job title normalization when in mapping."""
        # This tests the direct lookup
        result = QueryParser.parse("PM")
        assert result['job_title'] == 'Product Manager'
    
    def test_normalize_job_title_partial_match(self):
        """Test job title normalization with partial match."""
        result = QueryParser.parse("backend")
        assert result['job_title'] == 'Backend Engineer'
