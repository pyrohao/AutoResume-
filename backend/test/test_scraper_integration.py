import pytest
import asyncio
from backend.scraper import ShixiSengScraper, PlaywrightScraper, JobSearchParams, JobType


class TestShixiSengScraperIntegration:

    @pytest.mark.asyncio
    async def test_fetch_list_page(self):
        async with ShixiSengScraper() as scraper:
            url = "https://www.shixiseng.com/interns?page=1&type=intern&keyword=%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91&city=%E5%B9%BF%E5%B7%9E"
            html = await scraper.fetch_page(url)
            assert html is not None
            assert len(html) > 1000

    @pytest.mark.asyncio
    async def test_extract_job_links(self):
        async with ShixiSengScraper() as scraper:
            url = "https://www.shixiseng.com/interns?page=1&type=intern&keyword=%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91&city=%E5%B9%BF%E5%B7%9E"
            html = await scraper.fetch_page(url)
            links = await scraper.extract_job_links(html)
            assert isinstance(links, list)

    @pytest.mark.asyncio
    async def test_extract_job_details_from_list(self):
        async with ShixiSengScraper() as scraper:
            url = "https://www.shixiseng.com/interns?page=1&type=intern&keyword=%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91&city=%E5%B9%BF%E5%B7%9E"
            html = await scraper.fetch_page(url)
            jobs = await scraper.extract_job_details_from_list(html)
            assert isinstance(jobs, list)
            if jobs:
                job = jobs[0]
                assert hasattr(job, 'title')
                assert hasattr(job, 'company')
                assert hasattr(job, 'url')

    @pytest.mark.asyncio
    async def test_collect_jobs(self):
        params = JobSearchParams(
            keyword="后端开发",
            city="广州",
            type=JobType.INTERN,
            page=1,
            max_items=5
        )
        async with ShixiSengScraper() as scraper:
            jobs = await scraper.collect_jobs(params)
            assert isinstance(jobs, list)
            assert len(jobs) <= params.max_items


class TestPlaywrightScraperIntegration:

    @pytest.mark.asyncio
    async def test_playwright_browser_launch(self):
        async with PlaywrightScraper(headless=True) as scraper:
            assert scraper.browser is not None
            assert scraper.page is not None

    @pytest.mark.asyncio
    async def test_bypass_anti_bot(self):
        async with PlaywrightScraper(headless=True) as scraper:
            result = await scraper.bypass_anti_bot()
            assert result is True

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="需要实际网络请求，耗时较长")
    async def test_fetch_page_with_playwright(self):
        async with PlaywrightScraper(headless=True) as scraper:
            url = "https://www.shixiseng.com/interns?page=1&type=intern&keyword=%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91&city=%E5%B9%BF%E5%B7%9E"
            html = await scraper.fetch_page(url, wait_for=".intern-wrap.intern-item")
            assert html is not None
            assert len(html) > 1000


class TestScraperSelectors:

    def test_selectors_defined(self):
        from backend.scraper import ShixiSengScraper
        scraper = ShixiSengScraper()
        assert "job_list_container" in scraper.SELECTORS
        assert "job_link" in scraper.SELECTORS
        assert "detail_title" in scraper.SELECTORS
        assert "detail_description" in scraper.SELECTORS


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
