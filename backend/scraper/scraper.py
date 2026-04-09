import httpx
from bs4 import BeautifulSoup
from typing import List, Optional
from urllib.parse import urljoin
from .models import JobDetail, JobSearchParams
from .url_builder import URLBuilder


class ShixiSengScraper:
    BASE_URL = "https://www.shixiseng.com"

    SELECTORS = {
        "job_list_container": ".intern-wrap.interns-point.intern-item",
        "job_link": "a.title[href]",
        "job_title": ".intern-detail__job .title",
        "job_company": ".intern-detail__company .company-name",
        "job_salary": ".intern-detail__job .salary",
        "job_location": ".intern-detail__job .city",
        "job_deadline": ".intern-detail__job .deadline",
        "detail_title": ".new_job_name span",
        "detail_company": ".com-name",
        "detail_salary": ".job_money",
        "detail_location": ".com_position",
        "detail_description": ".job_detail",
        "detail_requirement": ".job_detail",
        "detail_deadline": ".cutom_font",
    }

    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        self.client = httpx.AsyncClient(
            timeout=self.timeout,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            await self.client.aclose()

    async def fetch_page(self, url: str) -> str:
        if not self.client:
            raise RuntimeError("Scraper not initialized. Use 'async with' context manager.")
        response = await self.client.get(url)
        response.raise_for_status()
        return response.text

    async def extract_job_links(self, html: str) -> List[str]:
        soup = BeautifulSoup(html, "lxml")
        links = []
        for item in soup.select(self.SELECTORS["job_list_container"]):
            link_tag = item.select_one(self.SELECTORS["job_link"])
            if link_tag and link_tag.get("href"):
                href = link_tag["href"]
                if not href.startswith("http"):
                    href = urljoin(self.BASE_URL, href)
                links.append(href)
        return links

    async def extract_job_details_from_list(self, html: str) -> List[JobDetail]:
        soup = BeautifulSoup(html, "lxml")
        jobs = []
        for item in soup.select(self.SELECTORS["job_list_container"]):
            job = JobDetail()

            link_tag = item.select_one(self.SELECTORS["job_link"])
            if link_tag:
                href = link_tag.get("href", "")
                job.url = urljoin(self.BASE_URL, href) if not href.startswith("http") else href

            title_tag = item.select_one(self.SELECTORS["job_title"])
            if title_tag:
                job.title = title_tag.get_text(strip=True)

            company_tag = item.select_one(self.SELECTORS["job_company"])
            if company_tag:
                job.company = company_tag.get_text(strip=True)

            salary_tag = item.select_one(self.SELECTORS["job_salary"])
            if salary_tag:
                job.salary = salary_tag.get_text(strip=True)

            location_tag = item.select_one(self.SELECTORS["job_location"])
            if location_tag:
                job.location = location_tag.get_text(strip=True)

            deadline_tag = item.select_one(self.SELECTORS["job_deadline"])
            if deadline_tag:
                job.deadline = deadline_tag.get_text(strip=True)

            jobs.append(job)
        return jobs

    async def fetch_job_detail(self, url: str) -> JobDetail:
        html = await self.fetch_page(url)
        return await self.parse_job_detail(html, url)

    async def parse_job_detail(self, html: str, url: str = "") -> JobDetail:
        soup = BeautifulSoup(html, "lxml")
        job = JobDetail()
        job.url = url

        title_tag = soup.select_one(self.SELECTORS["detail_title"])
        if title_tag:
            job.title = title_tag.get_text(strip=True)

        company_tag = soup.select_one(self.SELECTORS["detail_company"])
        if company_tag:
            job.company = company_tag.get_text(strip=True)

        salary_tag = soup.select_one(self.SELECTORS["detail_salary"])
        if salary_tag:
            job.salary = salary_tag.get_text(strip=True)

        location_tag = soup.select_one(self.SELECTORS["detail_location"])
        if location_tag:
            job.location = location_tag.get_text(strip=True)

        desc_tag = soup.select_one(self.SELECTORS["detail_description"])
        if desc_tag:
            job.description = desc_tag.get_text(strip=True)

        req_tag = soup.select_one(self.SELECTORS["detail_requirement"])
        if req_tag:
            job.requirement = req_tag.get_text(strip=True)

        deadline_tag = soup.select_one(self.SELECTORS["detail_deadline"])
        if deadline_tag:
            job.deadline = deadline_tag.get_text(strip=True)

        return job

    async def collect_jobs(self, params: JobSearchParams) -> List[JobDetail]:
        all_jobs = []
        collected = 0
        page = params.page

        while collected < params.max_items:
            url = URLBuilder.build(params)
            params.page = page

            try:
                html = await self.fetch_page(url)
                jobs = await self.extract_job_details_from_list(html)

                if not jobs:
                    break

                for job in jobs:
                    if collected >= params.max_items:
                        break
                    all_jobs.append(job)
                    collected += 1

                page += 1

                if len(jobs) < 10:
                    break

            except httpx.HTTPError as e:
                print(f"Error fetching page {page}: {e}")
                break

        return all_jobs

    async def collect_jobs_with_details(self, params: JobSearchParams) -> List[JobDetail]:
        all_jobs = []
        collected = 0
        page = params.page

        while collected < params.max_items:
            params.page = page
            url = URLBuilder.build(params)

            try:
                html = await self.fetch_page(url)
                links = await self.extract_job_links(html)

                if not links:
                    break

                for link in links:
                    if collected >= params.max_items:
                        break

                    try:
                        job = await self.fetch_job_detail(link)
                        all_jobs.append(job)
                        collected += 1
                    except Exception as e:
                        print(f"Error fetching job detail {link}: {e}")
                        continue

                page += 1

                if len(links) < 10:
                    break

            except httpx.HTTPError as e:
                print(f"Error fetching page {page}: {e}")
                break

        return all_jobs
