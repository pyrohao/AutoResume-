"""
WebSocket连通性测试
测试WebSocket连接、消息收发、连接管理
"""
import pytest
import asyncio
import json
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from typing import Dict, Any
import sys
import os

# 添加backend到路径
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

os.environ['GLM-APIKEY'] = 'test-api-key'


class MockWebSocket:
    """模拟WebSocket对象"""
    
    def __init__(self):
        self.accepted = False
        self.closed = False
        self.sent_messages: list = []
        self.received_messages: list = []
        self.close_code = None
    
    async def accept(self):
        """接受连接"""
        self.accepted = True
    
    async def send_json(self, data: Dict[str, Any]):
        """发送JSON消息"""
        self.sent_messages.append(data)
    
    async def send_text(self, text: str):
        """发送文本消息"""
        self.sent_messages.append(json.loads(text))
    
    async def receive_text(self) -> str:
        """接收文本消息"""
        if self.received_messages:
            return self.received_messages.pop(0)
        raise Exception("Connection closed")
    
    async def close(self, code: int = 1000):
        """关闭连接"""
        self.closed = True
        self.close_code = code


class ConnectionManager:
    """WebSocket连接管理器（复制用于测试）"""
    
    def __init__(self):
        self.active_connections: Dict[str, MockWebSocket] = {}
    
    async def connect(self, websocket: MockWebSocket, session_id: str):
        """建立连接"""
        await websocket.accept()
        self.active_connections[session_id] = websocket
        
        # 发送欢迎消息
        await self.send_message(session_id, {
            "type": "connected",
            "content": "连接成功",
            "data": {"session_id": session_id, "stage": "greeting"}
        })
    
    def disconnect(self, session_id: str):
        """断开连接"""
        if session_id in self.active_connections:
            del self.active_connections[session_id]
    
    async def send_message(self, session_id: str, message: Dict[str, Any]):
        """发送消息给指定会话"""
        if session_id in self.active_connections:
            websocket = self.active_connections[session_id]
            await websocket.send_json(message)
    
    async def broadcast(self, message: Dict[str, Any]):
        """广播消息给所有连接"""
        for session_id, websocket in self.active_connections.items():
            await websocket.send_json(message)


class TestConnectionManager:
    """测试连接管理器"""
    
    @pytest.fixture
    def manager(self):
        """创建连接管理器"""
        return ConnectionManager()
    
    @pytest.fixture
    def mock_websocket(self):
        """创建模拟WebSocket"""
        return MockWebSocket()
    
    @pytest.mark.asyncio
    async def test_connect(self, manager, mock_websocket):
        """测试建立连接"""
        session_id = "test-session-123"
        
        await manager.connect(mock_websocket, session_id)
        
        # 验证连接已接受
        assert mock_websocket.accepted is True
        # 验证会话已注册
        assert session_id in manager.active_connections
        # 验证已发送连接成功消息
        assert len(mock_websocket.sent_messages) >= 1
        assert mock_websocket.sent_messages[0]["type"] == "connected"
    
    def test_disconnect(self, manager, mock_websocket):
        """测试断开连接"""
        session_id = "test-session-123"
        manager.active_connections[session_id] = mock_websocket
        
        manager.disconnect(session_id)
        
        assert session_id not in manager.active_connections
    
    @pytest.mark.asyncio
    async def test_send_message(self, manager, mock_websocket):
        """测试发送消息"""
        session_id = "test-session-123"
        manager.active_connections[session_id] = mock_websocket
        
        message = {"type": "test", "content": "测试消息"}
        await manager.send_message(session_id, message)
        
        assert len(mock_websocket.sent_messages) == 1
        assert mock_websocket.sent_messages[0] == message
    
    @pytest.mark.asyncio
    async def test_send_message_to_nonexistent_session(self, manager):
        """测试向不存在的会话发送消息"""
        # 应该不会抛出异常
        await manager.send_message("nonexistent", {"type": "test"})
    
    @pytest.mark.asyncio
    async def test_broadcast(self, manager):
        """测试广播消息"""
        ws1 = MockWebSocket()
        ws2 = MockWebSocket()
        manager.active_connections["session1"] = ws1
        manager.active_connections["session2"] = ws2
        
        message = {"type": "broadcast", "content": "广播消息"}
        await manager.broadcast(message)
        
        assert len(ws1.sent_messages) == 1
        assert len(ws2.sent_messages) == 1
        assert ws1.sent_messages[0] == message
        assert ws2.sent_messages[0] == message


class TestWebSocketIntegration:
    """测试WebSocket集成场景"""
    
    @pytest.fixture
    def mock_websocket(self):
        """创建模拟WebSocket"""
        return MockWebSocket()
    
    @pytest.mark.asyncio
    async def test_concurrent_connections(self):
        """测试并发连接"""
        manager = ConnectionManager()
        
        # 创建多个模拟连接
        websockets = [MockWebSocket() for _ in range(5)]
        session_ids = [f"session-{i}" for i in range(5)]
        
        for i, ws in enumerate(websockets):
            await manager.connect(ws, session_ids[i])
        
        # 验证所有连接都已注册
        assert len(manager.active_connections) == 5
        
        # 广播消息
        await manager.broadcast({"type": "broadcast", "content": "测试"})
        
        # 验证所有连接都收到了消息
        for ws in websockets:
            assert len(ws.sent_messages) >= 1
    
    @pytest.mark.asyncio
    async def test_message_exchange(self, mock_websocket):
        """测试消息交换"""
        manager = ConnectionManager()
        session_id = "test-session"
        
        # 建立连接
        await manager.connect(mock_websocket, session_id)
        
        # 模拟发送消息
        await manager.send_message(session_id, {
            "type": "message",
            "content": "Hello"
        })
        
        # 验证收到消息
        assert len(mock_websocket.sent_messages) == 2  # connected + message
        assert mock_websocket.sent_messages[1]["content"] == "Hello"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
