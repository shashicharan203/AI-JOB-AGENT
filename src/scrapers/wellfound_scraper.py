"""
WellFound scraper using Playwright.
"""

from playwright.sync_api import sync_playwright

from src.models.job import Job
from src.models.job_collection import JobCollection
from src.logger import setup_logger

logger = setup_logger(__name__)


class WellFoundScraper:

    BASE_URL = "https://wellfound.com/jobs"

    def __init__(self):
        logger.info(
            "WellFoundScraper initialized"
        )

    def search(self, keyword: str):

        collection = JobCollection()

        try:

            with sync_playwright() as p:

                browser = p.chromium.launch(
                    headless=True
                )

                page = browser.new_page()

                search_url = (
                    f"{self.BASE_URL}?q={keyword}"
                )

                page.goto(
                    search_url,
                    timeout=60000,
                )

                page.wait_for_timeout(8000)

                links = page.query_selector_all(
                    "a"
                )

                logger.info(
                    f"Found {len(links)} links"
                )

                added = 0

                for link in links:

                    try:

                        text = (
                            link.inner_text()
                            .strip()
                        )

                        href = (
                            link.get_attribute(
                                "href"
                            )
                        )

                        if not text:
                            continue

                        if not href:
                            continue

                        if len(text) < 5:
                            continue

                        if "/jobs/" not in href:
                            continue

                        if not href.startswith(
                            "http"
                        ):
                            href = (
                                "https://wellfound.com"
                                + href
                            )

                        job = Job(
                            title=text[:100],
                            company="WellFound",
                            location="Remote",
                            job_type="Remote",
                            salary_range="Not Specified",
                            description="WellFound Job",
                            application_link=href,
                            source="WellFound"
                        )

                        collection.add_job(job)

                        added += 1

                        if added >= 20:
                            break

                    except Exception as e:

                        logger.warning(
                            f"Skipping link: {e}"
                        )

                        continue

                browser.close()

            logger.info(
                f"WellFound returned "
                f"{len(collection.jobs)} jobs"
            )

            return collection

        except Exception as e:

            logger.error(
                f"WellFound scraping failed: {e}"
            )

            return collection

    def close(self):
        logger.info(
            "WellFoundScraper session closed"
        )