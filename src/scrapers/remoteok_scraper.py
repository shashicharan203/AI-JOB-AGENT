"""
RemoteOK scraper using Playwright.
"""

from playwright.sync_api import sync_playwright

from src.models.job import Job
from src.logger import setup_logger

logger = setup_logger(__name__)


class RemoteOKScraper:

    BASE_URL = "https://remoteok.com/remote-ai-jobs"

    def __init__(self):
        logger.info(
            "RemoteOKScraper initialized"
        )

    def fetch(self, keyword: str):

        jobs = []

        try:

            with sync_playwright() as p:

                browser = p.chromium.launch(
                    headless=True
                )

                page = browser.new_page()

                search_url = self.BASE_URL

                page.goto(
                    search_url,
                    timeout=60000,
                )

                page.wait_for_timeout(5000)

                rows = page.query_selector_all(
                    "tr.job"
                )

                logger.info(
                    f"Found {len(rows)} rows"
                )

                for row in rows:

                    try:

                        title_el = row.query_selector(
                            "[itemprop='title']"
                        )

                        company_el = row.query_selector(
                            "[itemprop='name']"
                        )

                        link_el = row.query_selector(
                            "a"
                        )

                        if not title_el:
                            continue

                        title = (
                            title_el.inner_text()
                            .strip()
                        )

                        company = (
                            company_el.inner_text()
                            .strip()
                            if company_el
                            else "Unknown"
                        )

                        application_link = ""

                        if link_el:

                            href = (
                                link_el.get_attribute(
                                    "href"
                                )
                            )

                            if href:

                                if href.startswith("/"):
                                    application_link = (
                                        "https://remoteok.com"
                                        + href
                                    )
                                else:
                                    application_link = href

                        if not title:
                            continue

                        job = Job(
                            title=title,
                            company=company,
                            location="Remote",
                            job_type="Remote",
                            salary_range="Not Specified",
                            description="RemoteOK Job",
                            application_link=application_link,
                            source="RemoteOK"
                        )

                        jobs.append(job)

                    except Exception as e:

                        logger.warning(
                            f"Skipping row: {e}"
                        )

                        continue

                browser.close()

            logger.info(
                f"Parsed {len(jobs)} jobs"
            )

            return jobs

        except Exception as e:

            logger.error(
                f"RemoteOK scraping failed: {e}"
            )

            return []

    def close(self):
        logger.info(
            "RemoteOKScraper session closed"
        )