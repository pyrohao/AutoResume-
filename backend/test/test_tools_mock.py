"""
工具调用模拟测试
测试工具调用、参数验证、结果处理，使用Mock模拟爬虫
"""
import pytest
import asyncio
import json
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from typing import Dict, Any, List
from dataclasses import dataclass
import sys
import os

# 添加backend到路径
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# 设置环境变量
os.environ['GLM-APIKEY'] = 'test-api-key'


# 模拟数据类
@dataclass
class MockJob:
    """模拟岗位数据"""
    title: str
    company: str
    salary: str
    location: str
    requirement: str
    description: str
    deadline: str
    url: str


# 定义工具类用于测试
class BaseTool:
    """工具基类"""
    name: str = ""
    description: str = ""
    
    async def ainvoke(self, params: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError
    
    def invoke(self, params: Dict[str, Any]) -> Dict[str, Any]:
        return asyncio.run(self.ainvoke(params))


class JobSearchTool(BaseTool):
    """岗位搜索工具"""
    name = "job_search"
    description = "在实习僧网站搜索实习岗位"
    
    async def ainvoke(self, params: Dict[str, Any]) -> Dict[str, Any]:
        keyword = params.get("keyword", "")
        city = params.get("city", "")
        max_items = min(params.get("max_items", 10), 20)
        
        # 模拟返回结果
        return {
            "success": True,
            "total": 2,
            "keyword": keyword,
            "city": city,
            "jobs": [
                {
                    "id": "job1",
                    "title": f"{keyword}开发",
                    "company": "测试公司",
                    "salary": "200/天",
                    "location": city,
                    "requirement": "熟悉Python",
                    "description": "后端开发",
                    "deadline": "2024-12-31",
                    "url": "https://example.com/job1"
                }
            ]
        }


class JobDetailTool(BaseTool):
    """岗位详情工具"""
    name = "job_detail"
    description = "获取岗位详情"
    
    async def ainvoke(self, params: Dict[str, Any]) -> Dict[str, Any]:
        job_url = params.get("job_url", "")
        
        return {
            "success": True,
            "job": {
                "id": job_url.split("/")[-1] if "/" in job_url else "unknown",
                "title": "Python开发",
                "company": "测试公司",
                "salary": "200/天",
                "location": "广州",
                "requirement": "熟悉Python",
                "description": "后端开发",
                "deadline": "2024-12-31",
                "url": job_url
            }
        }


# 工具注册表
TOOLS = {
    "job_search": JobSearchTool(),
    "job_detail": JobDetailTool(),
}


def get_tool(name: str):
    return TOOLS.get(name)


def get_all_tools():
    return list(TOOLS.values())


class TestBaseTool:
    """测试工具基类"""
    
    def test_base_tool_not_implemented(self):
        """测试基类的ainvoke未实现"""
        tool = BaseTool()
        
        with pytest.raises(NotImplementedError):
            asyncio.run(tool.ainvoke({}))


class TestJobSearchTool:
    """测试岗位搜索工具"""
    
    @pytest.fixture
    def search_tool(self):
        return JobSearchTool()
    
    @pytest.mark.asyncio
    async def test_job_search_success(self, search_tool):
        """测试成功的岗位搜索"""
        params = {
            "keyword": "后端开发",
            "city": "广州",
            "page": 1,
            "max_items": 10
        }
        
        result = await search_tool.ainvoke(params)
        
        assert result["success"] is True
        assert result["total"] >= 0
        assert result["keyword"] == "后端开发"
        assert result["city"] == "广州"
        assert "jobs" in result
    
    @pytest.mark.asyncio
    async def test_job_search_empty_params(self, search_tool):
        """测试空参数搜索"""
        result = await search_tool.ainvoke({})
        
        assert result["success"] is True
        assert "jobs" in result


class TestJobDetailTool:
    """测试岗位详情工具"""
    
    @pytest.fixture
    def detail_tool(self):
        return JobDetailTool()
    
    @pytest.mark.asyncio
    async def test_job_detail_success(self, detail_tool):
        """测试成功的详情获取"""
        params = {
            "job_url": "https://www.shixiseng.com/job/detail123"
        }
        
        result = await detail_tool.ainvoke(params)
        
        assert result["success"] is True
        assert "job" in result
        assert result["job"]["title"] == "Python开发"


class TestToolRegistry:
    """测试工具注册表"""
    
    def test_get_existing_tool(self):
        """测试获取存在的工具"""
        tool = get_tool("job_search")
        assert tool is not None
        assert isinstance(tool, JobSearchTool)
        assert tool.name == "job_search"
    
    def test_get_nonexistent_tool(self):
        """测试获取不存在的工具"""
        tool = get_tool("nonexistent_tool")
        assert tool is None
    
    def test_get_all_tools(self):
        """测试获取所有工具"""
        tools = get_all_tools()
        assert len(tools) >= 2
        tool_names = [t.name for t in tools]
        assert "job_search" in tool_names
        assert "job_detail" in tool_names


class TestToolIntegration:
    """测试工具集成场景"""
    
    @pytest.mark.asyncio
    async def test_search_then_detail_flow(self):
        """测试搜索后获取详情的完整流程"""
        # 1. 搜索岗位
        search_tool = JobSearchTool()
        search_result = await search_tool.ainvoke({
            "keyword": "Python",
            "city": "广州"
        })
        
        assert search_result["success"] is True
        assert len(search_result["jobs"]) >= 0
        
        # 2. 获取详情
        detail_tool = JobDetailTool()
        detail_result = await detail_tool.ainvoke({
            "job_url": "https://example.com/job1"
        })
        
        assert detail_result["success"] is True
        assert detail_result["job"] is not None
    
    @pytest.mark.asyncio
    async def test_concurrent_tool_calls(self):
        """测试并发工具调用"""
        search_tool = JobSearchTool()
        
        # 并发执行多个搜索
        tasks = [
            search_tool.ainvoke({"keyword": f"关键词{i}", "city": "广州"})
            for i in range(3)
        ]
        
        results = await asyncio.gather(*tasks)
        
        # 验证所有调用都成功
        for result in results:
            assert result["success"] is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
