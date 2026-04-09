from urllib.parse import urlencode, quote
from typing import Optional
from .models import JobSearchParams, JobType, OfficialType, EnterpriseType


class URLBuilder:
    BASE_URL = "https://www.shixiseng.com/interns"

    @staticmethod
    def build(params: JobSearchParams) -> str:
        query_params = {
            "page": params.page,
            "type": params.type.value,
            "keyword": params.keyword if params.keyword else "",
            "city": params.city if params.city else "",
        }

        if params.area:
            query_params["area"] = params.area

        if params.months is not None:
            query_params["months"] = params.months

        if params.days is not None:
            query_params["days"] = params.days

        if params.degree:
            query_params["degree"] = params.degree

        if params.official and params.official != OfficialType.ENTRY:
            query_params["official"] = params.official.value

        if params.enterprise and params.enterprise != EnterpriseType.EMPTY:
            query_params["enterprise"] = params.enterprise.value

        if params.salary and params.salary != "-0":
            query_params["salary"] = params.salary

        # urlencode会自动处理中文编码，不需要手动quote
        return f"{URLBuilder.BASE_URL}?{urlencode(query_params)}"

    @staticmethod
    def build_list_url(
        keyword: str,
        city: str,
        page: int = 1,
        job_type: str = "intern",
        area: Optional[str] = None,
        months: Optional[int] = None,
        days: Optional[int] = None,
        degree: Optional[str] = None,
        official: str = "entry",
        enterprise: str = "",
        salary: str = "-0"
    ) -> str:
        params = JobSearchParams(
            keyword=keyword,
            city=city,
            type=JobType(job_type),
            page=page,
            area=area,
            months=months,
            days=days,
            degree=degree,
            official=OfficialType(official) if official else OfficialType.ENTRY,
            enterprise=EnterpriseType(enterprise) if enterprise else EnterpriseType.EMPTY,
            salary=salary
        )
        return URLBuilder.build(params)

    @staticmethod
    def parse_page_from_url(url: str) -> int:
        from urllib.parse import parse_qs, urlparse
        parsed = urlparse(url)
        query_params = parse_qs(parsed.query)
        return int(query_params.get("page", [1])[0])
