import asyncio
from typing import Optional, List
from playwright.async_api import async_playwright, Page, Browser, BrowserContext
from .models import JobDetail
from .scraper import ShixiSengScraper


class PlaywrightScraper:
    def __init__(self, headless: bool = True):
        self.headless = headless
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.playwright = None

    async def __aenter__(self):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-infobars",
                "--disable-web-security",
            ]
        )
        self.context = await self.browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="zh-CN",
        )
        await self.context.route("**/*", self._intercept_request)
        self.page = await self.context.new_page()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.page:
            await self.page.close()
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    async def _intercept_request(self, route):
        resource_type = route.request.resource_type
        if resource_type in ["image", "stylesheet", "font", "media"]:
            await route.abort()
        else:
            await route.continue_()

    async def wait_for_selector(self, selector: str, timeout: int = 30000):
        if not self.page:
            raise RuntimeError("Page not initialized")
        await self.page.wait_for_selector(selector, timeout=timeout)

    async def fetch_page(self, url: str, wait_for: Optional[str] = None) -> str:
        if not self.page:
            raise RuntimeError("Page not initialized")

        await self.page.goto(url, wait_until="networkidle", timeout=60000)

        if wait_for:
            try:
                await self.wait_for_selector(wait_for, timeout=30000)
            except Exception:
                pass

        await asyncio.sleep(2)
        return await self.page.content()

    async def extract_job_links(self, html: str) -> List[str]:
        scraper = ShixiSengScraper()
        return await scraper.extract_job_links(html)

    async def extract_job_details(self, html: str) -> List[JobDetail]:
        scraper = ShixiSengScraper()
        return await scraper.extract_job_details_from_list(html)

    async def fetch_and_parse_detail(self, url: str, wait_for: Optional[str] = None) -> JobDetail:
        if not self.page:
            raise RuntimeError("Page not initialized")

        await self.page.goto(url, wait_until="networkidle", timeout=60000)

        if wait_for:
            try:
                await self.wait_for_selector(wait_for, timeout=30000)
            except Exception:
                pass

        await asyncio.sleep(2)

        scraper = ShixiSengScraper()
        html = await self.page.content()
        return await scraper.parse_job_detail(html, url)

    async def scroll_page(self, scroll_pause: float = 1.0, scroll_times: int = 3):
        if not self.page:
            raise RuntimeError("Page not initialized")

        for _ in range(scroll_times):
            await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(scroll_pause)

    async def bypass_anti_bot(self) -> bool:
        if not self.page:
            return False

        await self.page.evaluate("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        await self.page.evaluate("""
            window.navigator.chrome = {
                runtime: {}
            };
        """)

        await self.page.evaluate("""
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
        """)

        await self.page.evaluate("""
            Object.defineProperty(navigator, 'languages', {
                get: () => ['zh-CN', 'zh', 'en']
            });
        """)

        return True
