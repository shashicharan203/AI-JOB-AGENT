import pytest
from src.utils.query_parser import QueryParser

@pytest.mark.parametrize(
    "query, expected_title, expected_location",
    [
        ("find aiml jobs in hyderabad", "ML Engineer", "Hyderabad"),
        ("Find data scientist positions in Bangalore", "Data Scientist", "Bangalore"),
        ("Backend engineer roles in Mumbai", "Backend Engineer", "Mumbai"),
        ("PM jobs in Delhi", "Product Manager", "Delhi"),
        ("Machine learning engineer in remote", "ML Engineer", "Remote"),
        ("looking for frontend developer in pune", "Frontend Engineer", "Pune"),
        ("search for devops engineer in gurgaon", "DevOps Engineer", "Gurgaon"),
        ("ai jobs in bangalore", "AI Engineer", "Bangalore"),
    ],
)
def test_query_parser_extracts_title_and_location(query, expected_title, expected_location):
    parsed = QueryParser.parse(query)

    assert parsed["job_title"] == expected_title
    assert parsed["location"] == expected_location
    assert parsed["raw_query"] == query
