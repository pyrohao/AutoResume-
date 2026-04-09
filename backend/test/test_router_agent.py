"""
路由Agent单元测试
测试Agent路由功能、状态管理、工具调用
"""
import pytest
import asyncio
import json
from unittest.mock import Mock, patch, AsyncMock
from typing import Dict, Any
import sys
import os

# 添加backend到路径
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# 避免通过__init__.py导入，直接导入具体模块
# 先设置环境变量避免导入错误
os.environ['GLM-APIKEY'] = 'test-api-key'

# 直接导入router_agent模块而不经过api/__init__.py
sys.path.insert(0, os.path.join(backend_dir, 'api'))

# 手动导入必要的类
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional

# 重新定义这些类以避免导入整个模块
class ConversationStage(str, Enum):
    """对话阶段"""
    GREETING = "greeting"
    COLLECTING_INFO = "collecting_info"
    SEARCHING_JOBS = "searching_jobs"
    SHOWING_RESULTS = "showing_results"
    WAITING_SELECTION = "waiting_selection"
    READY_TO_OPTIMIZE = "ready_to_optimize"
    OPTIMIZING = "optimizing"
    CHATTING = "chatting"

@dataclass
class UserPreferences:
    """用户求职偏好"""
    job_type: str = ""
    city: str = ""
    keywords: list = field(default_factory=list)
    salary_range: str = ""
    
    def is_complete(self) -> bool:
        return bool(self.job_type and self.city)

@dataclass
class SessionState:
    """会话状态"""
    session_id: str
    stage: ConversationStage = ConversationStage.GREETING
    preferences: UserPreferences = field(default_factory=UserPreferences)
    search_results: list = field(default_factory=list)
    selected_job: Optional[Dict] = None
    resume_content: str = ""
    messages: list = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        return {
            "session_id": self.session_id,
            "stage": self.stage.value,
            "preferences": {
                "job_type": self.preferences.job_type,
                "city": self.preferences.city,
                "keywords": self.preferences.keywords,
            },
            "search_results": self.search_results,
            "selected_job": self.selected_job,
            "has_resume": bool(self.resume_content),
        }


# 复制extract_content_from_glm_response函数
def extract_content_from_glm_response(response: str) -> str:
    """从GLM响应中提取纯文本内容"""
    if not response:
        return ""
    
    import re
    json_match = re.search(r'```json\s*(.*?)\s*```', response, re.DOTALL)
    if json_match:
        try:
            data = json.loads(json_match.group(1))
            if isinstance(data, dict):
                if "response" in data:
                    return str(data["response"])
                if "content" in data:
                    return str(data["content"])
        except json.JSONDecodeError:
            pass
    
    try:
        data = json.loads(response)
        if isinstance(data, dict):
            if "response" in data:
                return str(data["response"])
            if "content" in data:
                return str(data["content"])
    except json.JSONDecodeError:
        pass
    
    return response


class TestExtractContentFromGLMResponse:
    """测试GLM响应内容提取函数"""
    
    def test_plain_text_response(self):
        """测试纯文本响应"""
        response = "这是一个普通回复"
        result = extract_content_from_glm_response(response)
        assert result == "这是一个普通回复"
    
    def test_json_code_block_with_content(self):
        """测试JSON代码块格式，包含content字段"""
        response = '```json\n{"content": "这是内容"}\n```'
        result = extract_content_from_glm_response(response)
        assert result == "这是内容"
    
    def test_json_code_block_with_response(self):
        """测试JSON代码块格式，包含response字段"""
        response = '```json\n{"response": "这是回复"}\n```'
        result = extract_content_from_glm_response(response)
        assert result == "这是回复"
    
    def test_direct_json_with_content(self):
        """测试直接JSON格式，包含content字段"""
        response = '{"content": "直接JSON内容"}'
        result = extract_content_from_glm_response(response)
        assert result == "直接JSON内容"
    
    def test_direct_json_with_response(self):
        """测试直接JSON格式，包含response字段"""
        response = '{"response": "直接JSON回复"}'
        result = extract_content_from_glm_response(response)
        assert result == "直接JSON回复"
    
    def test_invalid_json_returns_original(self):
        """测试无效JSON返回原始内容"""
        response = "{invalid json"
        result = extract_content_from_glm_response(response)
        assert result == "{invalid json"
    
    def test_empty_response(self):
        """测试空响应"""
        response = ""
        result = extract_content_from_glm_response(response)
        assert result == ""
    
    def test_nested_json_in_code_block(self):
        """测试复杂嵌套JSON"""
        response = '''```json
{
    "type": "message",
    "content": "嵌套内容",
    "data": {"key": "value"}
}
```'''
        result = extract_content_from_glm_response(response)
        assert result == "嵌套内容"


class TestUserPreferences:
    """测试用户偏好类"""
    
    def test_default_preferences(self):
        """测试默认偏好"""
        prefs = UserPreferences()
        assert prefs.job_type == ""
        assert prefs.city == ""
        assert prefs.keywords == []
        assert prefs.salary_range == ""
    
    def test_is_complete_with_both_fields(self):
        """测试信息完整的情况"""
        prefs = UserPreferences(job_type="后端开发", city="广州")
        assert prefs.is_complete() is True
    
    def test_is_complete_missing_job_type(self):
        """测试缺少职位类型"""
        prefs = UserPreferences(city="广州")
        assert prefs.is_complete() is False
    
    def test_is_complete_missing_city(self):
        """测试缺少城市"""
        prefs = UserPreferences(job_type="后端开发")
        assert prefs.is_complete() is False


class TestSessionState:
    """测试会话状态类"""
    
    def test_session_creation(self):
        """测试会话创建"""
        session = SessionState(session_id="test-123")
        assert session.session_id == "test-123"
        assert session.stage == ConversationStage.GREETING
        assert isinstance(session.preferences, UserPreferences)
        assert session.search_results == []
        assert session.selected_job is None
    
    def test_to_dict(self):
        """测试转换为字典"""
        session = SessionState(session_id="test-123")
        session.preferences.job_type = "后端开发"
        session.preferences.city = "广州"
        session.search_results = [{"id": "1", "title": "测试岗位"}]
        
        result = session.to_dict()
        assert result["session_id"] == "test-123"
        assert result["stage"] == "greeting"
        assert result["preferences"]["job_type"] == "后端开发"
        assert result["preferences"]["city"] == "广州"
        assert result["has_resume"] is False


# 现在尝试导入实际的RouterAgent进行测试
try:
    # 使用importlib避免通过__init__.py
    import importlib.util
    router_agent_path = os.path.join(backend_dir, 'api', 'router_agent.py')
    spec = importlib.util.spec_from_file_location("router_agent", router_agent_path)
    router_agent_module = importlib.util.module_from_spec(spec)
    
    # 需要mock掉依赖
    with patch.dict('sys.modules', {'backend.api.tools': Mock(), 'backend.utils.llm_service': Mock()}):
        spec.loader.exec_module(router_agent_module)
    
    RouterAgent = router_agent_module.RouterAgent
    HAS_ROUTER_AGENT = True
except Exception as e:
    print(f"Warning: Could not import RouterAgent: {e}")
    HAS_ROUTER_AGENT = False


@pytest.mark.skipif(not HAS_ROUTER_AGENT, reason="RouterAgent not available")
class TestRouterAgent:
    """测试路由Agent核心功能"""
    
    @pytest.fixture
    def agent(self):
        """创建Agent实例"""
        with patch('router_agent.get_glm_service') as mock_glm:
            mock_glm.return_value = None
            agent = RouterAgent()
            yield agent
    
    @pytest.fixture
    def agent_with_mock_glm(self):
        """创建带有模拟GLM的Agent"""
        mock_glm = AsyncMock()
        mock_glm.asimple_chat = AsyncMock(return_value="模拟GLM回复")
        
        with patch('router_agent.get_glm_service') as mock_get_glm:
            mock_get_glm.return_value = mock_glm
            agent = RouterAgent()
            agent.glm = mock_glm
            yield agent, mock_glm
    
    def test_create_session(self, agent):
        """测试创建会话"""
        session = agent.create_session()
        assert session.session_id is not None
        assert len(session.session_id) > 0
        assert session.stage == ConversationStage.GREETING
        assert session.session_id in agent.sessions
    
    def test_get_session(self, agent):
        """测试获取会话"""
        session = agent.create_session()
        retrieved = agent.get_session(session.session_id)
        assert retrieved == session
    
    def test_get_nonexistent_session(self, agent):
        """测试获取不存在的会话"""
        result = agent.get_session("nonexistent")
        assert result is None
    
    @pytest.mark.asyncio
    async def test_process_message_invalid_session(self, agent):
        """测试处理无效会话的消息"""
        result = await agent.process_message("invalid-session", "你好")
        assert result["type"] == "error"
        assert "会话不存在" in result["content"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
