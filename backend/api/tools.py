"""
工具封装模块
将爬虫等功能封装为工具，供路由Agent调用
"""
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
import asyncio

from backend.scraper import ShixiSengScraper, JobSearchParams, JobType


class JobSearchInput(BaseModel):
    """岗位搜索工具输入参数"""
    keyword: str = Field(description="搜索关键词，如：后端开发、Python开发")
    city: str = Field(description="城市名称，如：广州、深圳、北京")
    page: int = Field(default=1, description="页码，默认为1")
    max_items: int = Field(default=10, description="最大返回岗位数量，默认为10，最多20")


class BaseTool:
    """工具基类（替代LangChain的BaseTool）"""
    name: str = ""
    description: str = ""
    
    async def ainvoke(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """异步调用工具"""
        raise NotImplementedError
    
    def invoke(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """同步调用工具"""
        return asyncio.run(self.ainvoke(params))


class JobSearchTool(BaseTool):
    """
    岗位搜索工具
    用于在实习僧网站搜索实习岗位
    """
    name = "job_search"
    description = """
    在实习僧网站搜索实习岗位。
    输入关键词和城市，返回匹配的岗位列表。
    必填参数：keyword（关键词）、city（城市）
    可选参数：page（页码）、max_items（最大数量）
    """
    
    async def ainvoke(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """异步执行搜索"""
        keyword = params.get("keyword", "")
        city = params.get("city", "")
        page = params.get("page", 1)
        max_items = min(params.get("max_items", 10), 20)
        
        search_params = JobSearchParams(
            keyword=keyword,
            city=city,
            type=JobType.INTERN,
            page=page,
            max_items=max_items
        )
        
        async with ShixiSengScraper() as scraper:
            # 使用带详情的抓取方法，获取完整的JD信息
            jobs = await scraper.collect_jobs_with_details(search_params)
            
            # 转换为字典列表
            job_list = []
            for job in jobs:
                # 安全处理可能为None的字段
                req = job.requirement or ""
                desc = job.description or ""
                
                job_list.append({
                    "id": job.url.split("/")[-1] if "/" in job.url else str(hash(job.url)),
                    "title": job.title or "未知职位",
                    "company": job.company or "未知公司",
                    "salary": job.salary or "薪资面议",
                    "location": job.location or city,
                    "requirement": req[:500] + "..." if len(req) > 500 else req,
                    "description": desc[:800] + "..." if len(desc) > 800 else desc,
                    "deadline": job.deadline or "尽快投递",
                    "url": job.url,
                })
            
            return {
                "success": True,
                "total": len(job_list),
                "keyword": keyword,
                "city": city,
                "jobs": job_list
            }


class JobDetailTool(BaseTool):
    """
    岗位详情工具
    获取指定岗位的详细信息
    """
    name = "job_detail"
    description = """
    获取指定岗位的详细信息。
    输入岗位详情页URL，返回完整的岗位信息。
    """
    
    async def ainvoke(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """异步获取详情"""
        job_url = params.get("job_url", "")
        
        async with ShixiSengScraper() as scraper:
            job = await scraper.fetch_job_detail(job_url)
            
            # 安全处理可能为None的字段
            return {
                "success": True,
                "job": {
                    "id": job_url.split("/")[-1] if "/" in job_url else str(hash(job_url)),
                    "title": job.title or "未知职位",
                    "company": job.company or "未知公司",
                    "salary": job.salary or "薪资面议",
                    "location": job.location or "未知地点",
                    "requirement": job.requirement or "",
                    "description": job.description or "",
                    "deadline": job.deadline or "尽快投递",
                    "url": job.url,
                }
            }


# 工具注册表
TOOLS = {
    "job_search": JobSearchTool(),
    "job_detail": JobDetailTool(),
}


def get_tool(name: str) -> Optional[BaseTool]:
    """获取指定名称的工具"""
    return TOOLS.get(name)


def get_all_tools() -> list:
    """获取所有可用工具"""
    return list(TOOLS.values())
