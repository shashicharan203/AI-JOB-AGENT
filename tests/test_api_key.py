import os
from src.scrapers.wellfound_scraper import WellFoundScraper


def test_firecrawl_api_key_configuration():
    scraper = WellFoundScraper()
    stats = scraper.get_stats()

    assert isinstance(stats, dict)
    assert "firecrawl_endpoint" in stats
    assert isinstance(stats["firecrawl_endpoint"], str)
    assert stats["firecrawl_endpoint"]

    api_key_present = bool(os.getenv("FIRECRAWL_API_KEY"))
    assert stats["api_key_configured"] == api_key_present
