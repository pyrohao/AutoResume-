"""
WebSocket 接口模块
提供实时双向通信，支持对话、工具调用、状态同步
"""
import json
import asyncio
from typing import Dict, Any
from fastapi import WebSocket, WebSocketDisconnect

from backend.api.router_agent import router_agent, ConversationStage
from backend.api.tools import get_tool


class ConnectionManager:
    """WebSocket连接管理器"""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.session_map: Dict[str, str] = {}  # 映射: websocket_id -> session_id
    
    async def connect(self, websocket: WebSocket, session_id: str):
        """建立连接"""
        await websocket.accept()
        
        # 检查是否已存在该session_id的连接
        if session_id in self.active_connections:
            # 关闭旧连接
            old_ws = self.active_connections[session_id]
            try:
                await old_ws.close()
            except:
                pass
        
        self.active_connections[session_id] = websocket
        
        # 检查是否已有会话，避免重复创建
        existing_session = router_agent.get_session(session_id)
        if existing_session:
            # 复用现有会话
            session = existing_session
            # 发送重新连接消息
            await self.send_message(session_id, {
                "type": "connected",
                "content": "连接已恢复",
                "data": {
                    "session_id": session.session_id,
                    "stage": session.stage.value,
                    "reconnected": True
                }
            })
        else:
            # 创建新会话，使用指定的session_id
            session = router_agent.create_session_with_id(session_id)
            
            # 发送连接成功消息
            await self.send_message(session_id, {
                "type": "connected",
                "content": "连接成功",
                "data": {
                    "session_id": session.session_id,
                    "stage": session.stage.value
                }
            })
            
            # 立即发送问候消息（主动问候，不等待用户输入）
            greeting = await router_agent.get_greeting_message()
            await self.send_message(session_id, greeting)
    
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


# 全局连接管理器
manager = ConnectionManager()


async def handle_websocket(websocket: WebSocket, session_id: str):
    """
    处理WebSocket连接
    
    消息格式:
    {
        "type": "message|select_job|upload_resume|get_status",
        "content": "消息内容",
        "data": {}
    }
    """
    await manager.connect(websocket, session_id)
    
    try:
        while True:
            # 接收消息
            raw_data = await websocket.receive_text()
            
            try:
                message = json.loads(raw_data)
            except json.JSONDecodeError:
                await manager.send_message(session_id, {
                    "type": "error",
                    "content": "消息格式错误，请发送JSON格式",
                    "data": {}
                })
                continue
            
            msg_type = message.get("type", "message")
            content = message.get("content", "")
            data = message.get("data", {})
            
            # 处理不同类型的消息
            if msg_type == "message":
                # 普通对话消息
                response = await router_agent.process_message(session_id, content)
                
                # 检查是否需要调用工具
                if response.get("type") == "tool_call":
                    tool_calls = response.get("tool_calls", [])
                    for tool_call in tool_calls:
                        tool_name = tool_call.get("name")
                        parameters = tool_call.get("parameters", {})
                        
                        # 执行工具
                        tool = get_tool(tool_name)
                        if tool:
                            try:
                                # 发送工具调用中状态
                                await manager.send_message(session_id, {
                                    "type": "tool_calling",
                                    "content": f"正在调用 {tool_name}...",
                                    "data": {"tool": tool_name}
                                })
                                
                                # 异步执行工具
                                result = await tool.ainvoke(parameters)
                                
                                # 处理工具结果
                                tool_response = router_agent.handle_tool_result(
                                    session_id, tool_name, result
                                )
                                await manager.send_message(session_id, tool_response)
                                
                            except Exception as e:
                                await manager.send_message(session_id, {
                                    "type": "error",
                                    "content": f"工具调用失败: {str(e)}",
                                    "data": {"tool": tool_name}
                                })
                        else:
                            await manager.send_message(session_id, {
                                "type": "error",
                                "content": f"未知工具: {tool_name}",
                                "data": {}
                            })
                else:
                    await manager.send_message(session_id, response)
            
            elif msg_type == "select_job":
                # 用户选择岗位
                job_id = data.get("job_id", "")
                if job_id:
                    response = await router_agent.process_message(
                        session_id, f"SELECT_JOB:{job_id}"
                    )
                    
                    # 发送响应给前端
                    await manager.send_message(session_id, response)
                    
                    # 检查是否需要触发优化流程
                    if response.get("trigger_workflow"):
                        workflow_params = response.get("workflow_params", {})
                        print(f"[WebSocket] 触发优化流程，参数: {workflow_params.keys()}")
                        
                        # 启动后台优化任务
                        asyncio.create_task(
                            run_optimization_workflow_with_params(
                                session_id, manager, workflow_params
                            )
                        )
                else:
                    await manager.send_message(session_id, {
                        "type": "error",
                        "content": "请选择有效的岗位",
                        "data": {}
                    })
            
            elif msg_type == "upload_resume":
                # 用户上传简历
                resume_content = data.get("resume_content", "")
                if resume_content:
                    response = await router_agent.process_message(session_id, resume_content)
                    
                    # 如果进入优化阶段，触发LangGraph工作流
                    if response.get("type") == "ready":
                        await manager.send_message(session_id, {
                            "type": "optimization_started",
                            "content": "简历优化流程已启动",
                            "data": response.get("data", {})
                        })
                        
                        # 获取会话信息，构建工作流参数
                        session = router_agent.get_session(session_id)
                        workflow_params = {
                            "resume_raw": resume_content,
                            "target_jd": session.selected_job if session else {},
                            "jd_list": session.search_results if session else []
                        }
                        
                        # 启动后台优化任务 - 使用新的Orchestrator
                        asyncio.create_task(
                            run_optimization_workflow_with_params(
                                session_id, manager, workflow_params
                            )
                        )
                    else:
                        await manager.send_message(session_id, response)
                else:
                    await manager.send_message(session_id, {
                        "type": "error",
                        "content": "简历内容不能为空",
                        "data": {}
                    })
            
            elif msg_type == "get_status":
                # 获取会话状态
                state = router_agent.get_session_state(session_id)
                await manager.send_message(session_id, {
                    "type": "status",
                    "content": "当前会话状态",
                    "data": state or {}
                })
            
            else:
                await manager.send_message(session_id, {
                    "type": "error",
                    "content": f"未知消息类型: {msg_type}",
                    "data": {}
                })
    
    except WebSocketDisconnect:
        print(f"WebSocket disconnected: {session_id}")
        manager.disconnect(session_id)
    except Exception as e:
        print(f"WebSocket error for {session_id}: {e}")
        try:
            await manager.send_message(session_id, {
                "type": "error",
                "content": f"服务器错误: {str(e)}",
                "data": {}
            })
        except:
            pass
        manager.disconnect(session_id)


async def run_optimization_workflow_with_params(
    session_id: str, 
    manager: ConnectionManager, 
    workflow_params: Dict[str, Any]
):
    """
    使用指定参数运行简历优化工作流
    由RouterAgent触发，自动读取简历后立即启动
    使用新的Orchestrator，向前端发送详细进度
    """
    try:
        from backend.api.optimization_orchestrator import OptimizationOrchestrator
        
        # 定义进度回调函数
        async def progress_callback(message: Dict[str, Any]):
            await manager.send_message(session_id, message)
        
        # 创建Orchestrator实例
        orchestrator = OptimizationOrchestrator(
            session_id=session_id,
            progress_callback=progress_callback
        )
        
        # 运行优化流程
        result = await orchestrator.run(
            resume_raw=workflow_params.get("resume_raw", ""),
            target_jd=workflow_params.get("target_jd", {}),
            jd_list=workflow_params.get("jd_list", [])
        )
        
        print(f"[Orchestrator] 优化流程完成，审核分数: {result.get('review_score', 0)}")
        
    except Exception as e:
        print(f"[Orchestrator] 优化流程出错: {e}")
        import traceback
        traceback.print_exc()
        await manager.send_message(session_id, {
            "type": "optimization_error",
            "content": f"❌ 优化过程出错: {str(e)}",
            "data": {"error": str(e)}
        })



