import pytest
from src.job_agent import JobAgent
from src.utils.query_parser import QueryParser


def test_query_parser_basic():
    parsed = QueryParser.parse("find aiml jobs in hyderabad")

    assert parsed["job_title"] == "ML Engineer"
    assert parsed["location"] == "Hyderabad"
    assert parsed["raw_query"] == "find aiml jobs in hyderabad"


@pytest.mark.integration
def test_job_agent_search_naukri_remoteok():
    agent = JobAgent()

    collection, csv_path = agent.search(
        job_title="Python Developer",
        location="Bangalore",
        pages=1,
        fetch_naukri=True,
        fetch_remoteok=True,
        fetch_wellfound=False,
        export_csv=False,
        show_report=False,
    )

    assert collection is not None
    assert hasattr(collection, "jobs")
    assert isinstance(collection.jobs, list)
    assert isinstance(collection.source_counts, dict)
    assert len(collection) >= 0
    assert csv_path is not None
