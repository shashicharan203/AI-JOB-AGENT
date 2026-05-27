"""
Query parser module for extracting job title and location from user queries.
Handles natural language queries and extracts structured search parameters.
"""

import re
from typing import Dict, Optional, Tuple
from src.logger import setup_logger

logger = setup_logger(__name__)


class QueryParser:
    """
    Parse natural language job search queries to extract job title and location.
    
    Handles various query formats:
    - "Find product manager roles in Bangalore"
    - "PM jobs in Mumbai"
    - "Senior engineer positions at Delhi"
    - "Data scientist roles"
    - "Product manager in Bangalore, India"
    """
    
    # Common location keywords
    LOCATION_KEYWORDS = {
        'in', 'at', 'from', 'based', 'based in', 'located in', 
        'location', 'city', 'area', 'region'
    }
    
    # Common job role prefixes/suffixes
    ROLE_KEYWORDS = {
        'roles', 'role', 'jobs', 'job', 'position', 'positions',
        'engineer', 'developer', 'manager', 'analyst', 'specialist',
        'scientist', 'architect', 'designer', 'lead'
    }
    
    # Common Indian cities
    COMMON_LOCATIONS = {
        'bangalore': 'Bangalore',
        'bengaluru': 'Bangalore',
        'mumbai': 'Mumbai',
        'delhi': 'Delhi',
        'delhi ncr': 'Delhi NCR',
        'ncr': 'Delhi NCR',
        'hyderabad': 'Hyderabad',
        'pune': 'Pune',
        'chennai': 'Chennai',
        'kolkata': 'Kolkata',
        'gurgaon': 'Gurgaon',
        'noida': 'Noida',
        'ahmedabad': 'Ahmedabad',
        'jaipur': 'Jaipur',
        'lucknow': 'Lucknow',
        'indore': 'Indore',
        'kochi': 'Kochi',
        'remote': 'Remote',
        'wfh': 'Remote',
        'work from home': 'Remote',
    }
    
    # Common job titles (for normalization)
    JOB_TITLES = {
        'pm': 'Product Manager',
        'product manager': 'Product Manager',
        'manager': 'Manager',
        'engineer': 'Engineer',
        'developer': 'Developer',
        'backend': 'Backend Engineer',
        'backend engineer': 'Backend Engineer',
        'backend developer': 'Backend Engineer',
        'frontend': 'Frontend Engineer',
        'frontend engineer': 'Frontend Engineer',
        'frontend developer': 'Frontend Engineer',
        'fullstack': 'Fullstack Engineer',
        'full stack': 'Fullstack Engineer',
        'full-stack': 'Fullstack Engineer',
        'full stack engineer': 'Fullstack Engineer',
        'full-stack engineer': 'Fullstack Engineer',
        'fullstack engineer': 'Fullstack Engineer',
        'devops': 'DevOps Engineer',
        'devops engineer': 'DevOps Engineer',
        'data scientist': 'Data Scientist',
        'data science': 'Data Scientist',
        'data analyst': 'Data Analyst',
        'qa': 'QA Engineer',
        'qa engineer': 'QA Engineer',
        'qe': 'QA Engineer',
        'ml engineer': 'ML Engineer',
        'ml': 'ML Engineer',
        'machine learning': 'ML Engineer',
        'machine learning engineer': 'ML Engineer',
        'ai engineer': 'AI Engineer',
        'designer': 'Designer',
        'product designer': 'Product Designer',
        'ux designer': 'UX Designer',
        'ui designer': 'UI Designer',
        'graphic designer': 'Graphic Designer',
        'seo specialist': 'SEO Specialist',
        'business analyst': 'Business Analyst',
        'solutions architect': 'Solutions Architect',
        'system architect': 'System Architect',
        'scrum master': 'Scrum Master',
        'tech lead': 'Tech Lead',
        'team lead': 'Team Lead',
        'sales engineer': 'Sales Engineer',
        'support engineer': 'Support Engineer',
    }
    
    @classmethod
    def parse(cls, query: str) -> Dict[str, Optional[str]]:
        """
        Parse a natural language query to extract job title and location.
        
        Args:
            query: Natural language query string
            
        Returns:
            Dictionary with 'job_title' and 'location' keys
            
        Example:
            >>> QueryParser.parse("Find product manager roles in Bangalore")
            {'job_title': 'Product Manager', 'location': 'Bangalore', 'raw_query': 'Find product manager roles in Bangalore'}
        """
        if not query or not isinstance(query, str):
            logger.warning(f"Invalid query: {query}")
            return {
                'job_title': None,
                'location': None,
                'raw_query': query
            }
        
        # Clean and normalize query
        query = query.strip()
        logger.debug(f"Parsing query: {query}")
        
        # Extract location
        location = cls._extract_location(query)
        
        # Remove location part from query for job title extraction
        query_without_location = cls._remove_location(query, location)
        
        # Extract job title
        job_title = cls._extract_job_title(query_without_location)
        
        result = {
            'job_title': job_title,
            'location': location,
            'raw_query': query
        }
        
        logger.info(f"Parsed query - Title: '{job_title}', Location: '{location}'")
        return result
    
    @classmethod
    def _extract_location(cls, query: str) -> Optional[str]:
        """
        Extract location from query using keyword matching.
        
        Args:
            query: Query string
            
        Returns:
            Normalized location name or None
        """
        query_lower = query.lower()
        
        # Look for location keywords
        for keyword in cls.LOCATION_KEYWORDS:
            pattern = rf'\b{keyword}\s+([a-zA-Z\s]+?)(?:\s*,|\s+(?:for|to|and|in|at)|$)'
            match = re.search(pattern, query_lower, re.IGNORECASE)
            if match:
                location = match.group(1).strip()
                # Normalize location
                normalized = cls._normalize_location(location)
                if normalized:
                    return normalized
        
        # Direct location matching
        for loc_key, loc_value in cls.COMMON_LOCATIONS.items():
            if re.search(rf'\b{loc_key}\b', query_lower):
                return loc_value
        
        return None
    
    @classmethod
    def _remove_location(cls, query: str, location: Optional[str]) -> str:
        """
        Remove location part from query.
        
        Args:
            query: Original query
            location: Location to remove
            
        Returns:
            Query with location removed
        """
        if not location:
            return query
        
        # Remove location keywords and location
        for keyword in cls.LOCATION_KEYWORDS:
            pattern = rf'\b{keyword}\s+{re.escape(location)}\b'
            query = re.sub(pattern, '', query, flags=re.IGNORECASE)
        
        # Remove location directly
        pattern = rf'\b{re.escape(location)}\b'
        query = re.sub(pattern, '', query, flags=re.IGNORECASE)
        
        return query.strip()
    
    @classmethod
    def _extract_job_title(cls, query: str) -> Optional[str]:
        """
        Extract and normalize job title from query.
        
        Args:
            query: Query string (ideally with location removed)
            
        Returns:
            Normalized job title or None
        """
        if not query:
            return None
        
        query_lower = query.lower()
        
        # Remove common prefixes/words
        prefixes = ['find', 'search', 'looking for', 'find me', 'show me', 'i want', 'get me']
        for prefix in prefixes:
            query_lower = re.sub(rf'^{prefix}\s+', '', query_lower)
        
        # Remove common suffixes
        suffixes = ['roles', 'role', 'jobs', 'job', 'position', 'positions', 'vacancies', 'vacancy']
        for suffix in suffixes:
            query_lower = re.sub(rf'\s+{suffix}s?$', '', query_lower)
            query_lower = re.sub(rf'\s+{suffix}s?\b', '', query_lower)
        
        query_cleaned = query_lower.strip()
        
        # If nothing left after cleaning, return None
        if not query_cleaned or query_cleaned in suffixes:
            return None
        
        # Direct lookup in JOB_TITLES
        if query_cleaned in cls.JOB_TITLES:
            return cls.JOB_TITLES[query_cleaned]
        
        # Longest match first (more specific matches)
        matches = []
        for title_key, title_value in cls.JOB_TITLES.items():
            if title_key in query_cleaned:
                matches.append((len(title_key), title_key, title_value))
        
        if matches:
            matches.sort(reverse=True)  # Sort by length (longest first)
            return matches[0][2]  # Return the value of the longest match
        
        # If no normalized title found, return a capitalized fallback
        return query_cleaned.title()
    
    @classmethod
    def _normalize_location(cls, location: str) -> Optional[str]:
        """
        Normalize location string.
        
        Args:
            location: Location string
            
        Returns:
            Normalized location or None if not found
        """
        if not location:
            return None
        
        location_lower = location.lower().strip()
        
        # Check direct match in common locations
        if location_lower in cls.COMMON_LOCATIONS:
            return cls.COMMON_LOCATIONS[location_lower]
        
        # Check partial match
        for loc_key, loc_value in cls.COMMON_LOCATIONS.items():
            if loc_key in location_lower or location_lower in loc_key:
                return loc_value
        
        # If not found in common locations, return original with proper capitalization
        return location.title()
    
    @classmethod
    def parse_advanced(cls, query: str) -> Dict[str, any]:
        """
        Advanced parsing with additional parameters extraction.
        
        Extracts:
        - job_title
        - location
        - job_type (full-time, part-time, contract, freelance)
        - experience_level (entry-level, mid-level, senior)
        - salary_range (if mentioned)
        
        Args:
            query: Natural language query string
            
        Returns:
            Dictionary with extracted parameters
        """
        result = cls.parse(query)
        
        # Extract job type
        job_type = cls._extract_job_type(query)
        result['job_type'] = job_type
        
        # Extract experience level
        experience_level = cls._extract_experience_level(query)
        result['experience_level'] = experience_level
        
        # Extract salary range
        salary_range = cls._extract_salary_range(query)
        result['salary_range'] = salary_range
        
        return result
    
    @classmethod
    def _extract_job_type(cls, query: str) -> Optional[str]:
        """Extract employment type from query."""
        query_lower = query.lower()
        
        job_types = {
            'full.?time|permanent|perm': 'Full-time',
            'part.?time': 'Part-time',
            'contract|contractual': 'Contract',
            'freelance': 'Freelance',
            'internship|intern': 'Internship',
        }
        
        for pattern, job_type in job_types.items():
            if re.search(pattern, query_lower):
                return job_type
        
        return None
    
    @classmethod
    def _extract_experience_level(cls, query: str) -> Optional[str]:
        """Extract experience level from query."""
        query_lower = query.lower()
        
        levels = {
            r'\b(fresher|entry.?level|junior|0.?1 year|beginner)\b': 'Entry-level',
            r'\b(mid.?level|mid|intermediate|2.?5 years)\b': 'Mid-level',
            r'\b(senior|sr|lead|3\+ years|5\+ years|expert)\b': 'Senior',
        }
        
        for pattern, level in levels.items():
            if re.search(pattern, query_lower):
                return level
        
        return None
    
    @classmethod
    def _extract_salary_range(cls, query: str) -> Optional[str]:
        """Extract salary range from query."""
        # Pattern: 5L - 10L, 50000 - 100000, etc.
        pattern = r'(\d+(?:[\.,]\d+)*)\s*(?:L|Lac|Lakh|K|Thousand)?[\s-]*(?:to|-)[\s-]*(\d+(?:[\.,]\d+)*)\s*(?:L|Lac|Lakh|K|Thousand)?'
        match = re.search(pattern, query)
        if match:
            return f"{match.group(1)} - {match.group(2)}"
        return None
