import pytest
import asyncio
from backend.scraper.models import JobSearchParams, JobType, OfficialType, EnterpriseType, JobDetail
from backend.scraper.url_builder import URLBuilder


class TestURLBuilder:

    def test_build_basic_url(self):
        params = JobSearchParams(
            keyword="后端开发",
            city="广州",
            type=JobType.INTERN,
            page=1
        )
        url = URLBuilder.build(params)
        assert "https://www.shixiseng.com/interns" in url
        assert "keyword=%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91" in url
        assert "city=%E5%B9%BF%E5%9C%BA" in url
        assert "type=intern" in url
        assert "page=1" in url

    def test_build_url_with_all_params(self):
        params = JobSearchParams(
            keyword="Python开发",
            city="深圳",
            type=JobType.INTERN,
            page=2,
            area="南山区",
            months=3,
            days=5,
            degree="本科",
            official=OfficialType.ENTRY,
            enterprise=EnterpriseType.FAMOUS,
            salary="-0"
        )
        url = URLBuilder.build(params)
        assert "page=2" in url
        assert "area=%E5%8D%97%E5%B1%B1%E5%8C%BA" in url
        assert "months=3" in url
        assert "days=5" in url
        assert "degree=%E6%9C%AC%E7%A7%91" in url
        assert "official=entry" in url
        assert "enterprise=famous" in url

    def test_build_url_with_campus_type(self):
        params = JobSearchParams(
            keyword="校招",
            city="北京",
            type=JobType.CAMPUS,
            page=1
        )
        url = URLBuilder.build(params)
        assert "type=campus" in url

    def test_build_list_url_helper(self):
        url = URLBuilder.build_list_url(
            keyword="前端开发",
            city="上海",
            page=1,
            job_type="intern",
            area="浦东新区",
            months=6,
            days=4
        )
        assert "keyword=%E5%89%8D%E7%AB%AF%E5%BC%80%E5%8F%91" in url
        assert "city=%E4%B8%8A%E6%B5%B7" in url
        assert "area=%E6%B5%A6%E4%B8%9C%E6%96%B0%E5%8C%BA" in url
        assert "months=6" in url
        assert "days=4" in url

    def test_parse_page_from_url(self):
        url = "https://www.shixiseng.com/interns?page=5&type=intern"
        page = URLBuilder.parse_page_from_url(url)
        assert page == 5


class TestJobSearchParams:

    def test_default_values(self):
        params = JobSearchParams(keyword="测试", city="广州")
        assert params.page == 1
        assert params.type == JobType.INTERN
        assert params.salary == "-0"
        assert params.official == OfficialType.ENTRY

    def test_months_range_validation(self):
        with pytest.raises(Exception):
            JobSearchParams(keyword="测试", city="广州", months=15)

    def test_days_range_validation(self):
        with pytest.raises(Exception):
            JobSearchParams(keyword="测试", city="广州", days=8)


class TestJobDetail:

    def test_job_detail_creation(self):
        job = JobDetail(
            title="后端开发实习生",
            company="某科技公司",
            salary="150-200/天",
            location="广州市天河区",
            requirement="本科在读",
            description="负责后端开发",
            deadline="2026-04-30",
            url="/intern/inn_abc123"
        )
        assert job.title == "后端开发实习生"
        assert job.company == "某科技公司"
        assert job.salary == "150-200/天"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
