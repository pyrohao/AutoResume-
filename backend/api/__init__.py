"""
API 模块
提供REST API和WebSocket接口
"""
from backend.api.main import app
from backend.api.router_agent import router_agent, RouterAgent, ConversationStage
from backend.api.tools import (
    JobSearchTool,
    JobDetailTool,
    get_tool,
    get_all_tools,
)
from backend.api.websocket import (
    handle_websocket,
    ConnectionManager,
    manager,
)

__all__ = [
    # FastAPI应用
    "app",
    
    # 路由Agent
    "router_agent",
    "RouterAgent",
    "ConversationStage",
    
    # 工具
    "JobSearchTool",
    "JobDetailTool",
    "get_tool",
    "get_all_tools",
    
    # WebSocket
    "handle_websocket",
    "ConnectionManager",
    "manager",
]
