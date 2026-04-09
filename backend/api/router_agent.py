"""
路由Agent - 常驻对话Agent
负责与用户对话、收集信息、调用工具、管理会话状态
使用智谱AI GLM-4.7-Flash模型
"""
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import json
import uuid
import os
import re

from backend.api.tools import get_all_tools
from backend.utils.llm_service import get_glm_service, Message


# 辅助函数：从GLM响应中提取纯文本内容
def extract_content_from_glm_response(response: str) -> str:
    """
    从GLM响应中提取纯文本内容
    GLM有时会返回JSON格式，需要解析提取content字段
    """
    if not response:
        return ""
    
    # 尝试查找JSON代码块
    json_match = re.search(r'```json\s*(.*?)\s*```', response, re.DOTALL)
    if json_match:
        try:
            data = json.loads(json_match.group(1))
            if isinstance(data, dict):
                # 优先返回response字段，其次是content字段
                if "response" in data:
                    return str(data["response"])
                if "content" in data:
                    return str(data["content"])
        except json.JSONDecodeError:
            pass
    
    # 尝试直接解析整个响应为JSON
    try:
        data = json.loads(response)
        if isinstance(data, dict):
            if "response" in data:
                return str(data["response"])
            if "content" in data:
                return str(data["content"])
    except json.JSONDecodeError:
        pass
    
    # 返回原始内容
    return response


class ConversationStage(str, Enum):
    """对话阶段"""
    GREETING = "greeting"  # 问候/初始阶段
    COLLECTING_INFO = "collecting_info"  # 收集求职偏好
    SEARCHING_JOBS = "searching_jobs"  # 搜索岗位中
    SHOWING_RESULTS = "showing_results"  # 展示搜索结果
    WAITING_SELECTION = "waiting_selection"  # 等待用户选择岗位
    READY_TO_OPTIMIZE = "ready_to_optimize"  # 准备开始优化
    OPTIMIZING = "optimizing"  # 优化进行中
    CHATTING = "chatting"  # 闲聊模式


@dataclass
class UserPreferences:
    """用户求职偏好"""
    job_type: str = ""  # 职位类型
    city: str = ""  # 城市
    keywords: List[str] = field(default_factory=list)  # 关键词
    salary_range: str = ""  # 薪资范围（可选）
    
    def is_complete(self) -> bool:
        """检查必要信息是否完整"""
        return bool(self.job_type and self.city)


@dataclass
class SessionState:
    """会话状态"""
    session_id: str
    stage: ConversationStage = ConversationStage.GREETING
    preferences: UserPreferences = field(default_factory=UserPreferences)
    search_results: List[Dict] = field(default_factory=list)
    selected_job: Optional[Dict] = None
    resume_content: str = ""
    messages: List[Dict] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        """转换为字典"""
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


class RouterAgent:
    """
    路由Agent
    负责与用户对话、理解意图、调用工具、管理流程
    使用智谱AI GLM-4.7-Flash模型
    """
    
    SYSTEM_PROMPT = """你是AutoResume智能助手，专门帮助用户优化简历以匹配目标岗位。

## 你的职责
1. 友好地与用户对话，了解他们的求职需求
2. 收集必要信息：职位类型、目标城市
3. 调用工具搜索相关岗位
4. 引导用户选择目标岗位
5. 在用户选择岗位后，准备开始简历优化流程

## 对话阶段
1. **问候阶段**：主动打招呼，介绍自己
2. **信息收集**：询问职位类型和目标城市
3. **搜索展示**：调用工具搜索岗位，展示结果
4. **选择引导**：引导用户从搜索结果中选择一个岗位
5. **准备优化**：确认用户选择后，准备开始优化

## 工具调用
- 当收集到职位和城市信息后，调用 `job_search` 工具搜索岗位
- 工具参数：keyword（职位关键词）、city（城市）、max_items（数量，默认10）

## 响应格式
你的响应必须是JSON格式：
{
    "type": "message|tool_call|job_results|selection_prompt|ready",
    "content": "对话内容",
    "data": {},  // 附加数据
    "tool_calls": []  // 需要调用的工具
}

## 约束
- 保持友好、专业的语气
- 不要虚构岗位信息
- 只有在收集到必要信息后才调用搜索工具
- 用户选择岗位后，提示用户可以输入简历内容开始优化"""

    def __init__(self):
        self.sessions: Dict[str, SessionState] = {}
        self.tools = get_all_tools()
        # 初始化GLM服务
        try:
            self.glm = get_glm_service()
            print("✅ GLM服务初始化成功")
        except Exception as e:
            print(f"⚠️ GLM服务初始化失败: {e}")
            print("请设置环境变量 GLM-APIKEY")
            self.glm = None
    
    def create_session(self) -> SessionState:
        """创建新会话（自动生成ID）"""
        session_id = str(uuid.uuid4())
        return self.create_session_with_id(session_id)
    
    def create_session_with_id(self, session_id: str) -> SessionState:
        """使用指定ID创建新会话"""
        session = SessionState(session_id=session_id)
        self.sessions[session_id] = session
        return session
    
    def get_session(self, session_id: str) -> Optional[SessionState]:
        """获取会话状态"""
        return self.sessions.get(session_id)
    
    async def process_message(self, session_id: str, user_message: str) -> Dict[str, Any]:
        """
        处理用户消息
        
        Args:
            session_id: 会话ID
            user_message: 用户输入的消息
            
        Returns:
            响应数据
        """
        session = self.get_session(session_id)
        if not session:
            return {
                "type": "error",
                "content": "会话不存在，请重新连接",
                "data": {}
            }
        
        # 记录用户消息
        session.messages.append({"role": "user", "content": user_message})
        
        # 根据当前阶段处理
        if session.stage == ConversationStage.GREETING:
            return await self._handle_greeting(session, user_message)
        
        elif session.stage == ConversationStage.COLLECTING_INFO:
            return await self._handle_collecting_info(session, user_message)
        
        elif session.stage == ConversationStage.WAITING_SELECTION:
            return await self._handle_job_selection(session, user_message)
        
        elif session.stage == ConversationStage.READY_TO_OPTIMIZE:
            return await self._handle_ready_to_optimize(session, user_message)
        
        else:
            # 闲聊模式
            return await self._handle_chat(session, user_message)
    
    async def get_greeting_message(self) -> Dict[str, Any]:
        """获取问候消息（连接后立即发送）"""
        greeting = """你好！我是AutoResume智能助手，专门帮助你优化简历匹配理想岗位。🎯

我可以帮你：
1. 🔍 搜索目标城市的实习/校招岗位
2. 📄 分析你的简历与目标岗位的匹配度
3. ✨ 基于你的真实经历优化简历内容
4. 📊 评估优化后的简历质量

**请直接告诉我你想找什么岗位和城市**，例如：
- "广州后端开发"
- "深圳产品经理"
- "北京Java开发"

我会立即为你搜索相关岗位！"""
        
        return {
            "type": "message",
            "content": greeting,
            "data": {"stage": ConversationStage.COLLECTING_INFO.value}
        }
    
    async def _handle_greeting(self, session: SessionState, message: str) -> Dict[str, Any]:
        """处理问候阶段 - 用户回复后直接进入信息收集"""
        session.stage = ConversationStage.COLLECTING_INFO
        # 将消息传递给信息收集处理
        return await self._handle_collecting_info(session, message)
    
    async def _handle_collecting_info(self, session: SessionState, message: str) -> Dict[str, Any]:
        """处理信息收集阶段 - 智能提取参数并立即执行搜索"""
        if not message:
            return {
                "type": "message",
                "content": "请告诉我你想找什么岗位和城市，例如：\"广州后端开发\"",
                "data": {"stage": session.stage.value}
            }
        
        # 智能提取城市和职位类型
        extracted_city = ""
        extracted_job = ""
        
        message_lower = message.lower()
        
        # 提取城市
        cities = ["北京", "上海", "广州", "深圳", "杭州", "成都", "武汉", "西安", "南京", "苏州", "长沙", "厦门"]
        for city in cities:
            if city in message:
                extracted_city = city
                break
        
        # 提取职位类型（更智能的匹配）
        job_patterns = [
            ("后端开发", ["后端", "后台", "server", "backend"]),
            ("前端开发", ["前端", "frontend", "web"]),
            ("Java开发", ["java", "j2ee", "spring"]),
            ("Python开发", ["python", "django", "flask"]),
            ("产品经理", ["产品", "pm", "产品经理"]),
            ("测试工程师", ["测试", "qa", "test"]),
            ("算法工程师", ["算法", "机器学习", "ai", "深度学习"]),
            ("运维工程师", ["运维", "devops", "sre"]),
            ("数据分析师", ["数据分析", "数据挖掘", "bi"]),
            ("UI设计师", ["ui", "设计师", "设计"]),
            ("运营", ["运营", "新媒体", "内容运营"]),
        ]
        
        for job_name, keywords in job_patterns:
            for keyword in keywords:
                if keyword in message_lower:
                    extracted_job = job_name
                    break
            if extracted_job:
                break
        
        # 如果没匹配到特定职位，但包含"开发"或"工程师"
        if not extracted_job and ("开发" in message or "工程师" in message):
            # 提取关键词作为职位
            extracted_job = message.strip()
        
        # 更新会话偏好
        if extracted_city:
            session.preferences.city = extracted_city
        if extracted_job:
            session.preferences.job_type = extracted_job
        
        # 检查信息是否完整
        if session.preferences.is_complete():
            # 信息完整，立即执行搜索
            session.stage = ConversationStage.SEARCHING_JOBS
            return {
                "type": "tool_call",
                "content": f"🔍 正在搜索 **{session.preferences.city}** 的 **{session.preferences.job_type}** 岗位...",
                "data": {
                    "stage": session.stage.value,
                    "preferences": {
                        "job_type": session.preferences.job_type,
                        "city": session.preferences.city
                    }
                },
                "tool_calls": [{
                    "name": "job_search",
                    "parameters": {
                        "keyword": session.preferences.job_type,
                        "city": session.preferences.city,
                        "max_items": 10
                    }
                }]
            }
        
        # 信息不完整，提示用户提供缺失的信息
        missing = []
        if not session.preferences.job_type:
            missing.append("职位类型（如：后端开发、产品经理）")
        if not session.preferences.city:
            missing.append("目标城市（如：广州、深圳）")
        
        return {
            "type": "message",
            "content": f"请补充以下信息：{', '.join(missing)}\n\n例如直接发送：\"广州后端开发\"",
            "data": {"stage": session.stage.value}
        }
    
    def handle_tool_result(self, session_id: str, tool_name: str, result: Dict) -> Dict[str, Any]:
        """处理工具调用结果"""
        session = self.get_session(session_id)
        if not session:
            return {"type": "error", "content": "会话不存在"}
        
        if tool_name == "job_search":
            if result.get("success"):
                session.search_results = result.get("jobs", [])
                session.stage = ConversationStage.WAITING_SELECTION
                
                return {
                    "type": "job_results",
                    "content": f"为你找到 {result.get('total', 0)} 个相关岗位，请从左侧列表中选择一个目标岗位。",
                    "data": {
                        "stage": session.stage.value,
                        "jobs": session.search_results,
                        "total": result.get("total", 0),
                        "keyword": result.get("keyword"),
                        "city": result.get("city")
                    }
                }
            else:
                return {
                    "type": "error",
                    "content": "搜索岗位时出现错误，请稍后重试",
                    "data": {"error": result.get("error", "未知错误")}
                }
        
        return {"type": "message", "content": "工具调用完成", "data": result}
    
    async def _handle_job_selection(self, session: SessionState, message: str) -> Dict[str, Any]:
        """处理岗位选择 - 选择后立即启动优化流程"""
        if message.startswith("SELECT_JOB:"):
            job_id = message.replace("SELECT_JOB:", "").strip()
            
            selected = None
            for job in session.search_results:
                if job.get("id") == job_id:
                    selected = job
                    break
            
            if selected:
                session.selected_job = selected
                session.stage = ConversationStage.OPTIMIZING  # 直接进入优化阶段
                
                # 自动读取用户上传的简历文件
                print(f"[RouterAgent] 用户选择岗位: {selected['title']} @ {selected['company']}")
                print(f"[RouterAgent] 正在自动读取简历...")
                
                resume_content = self._load_user_resume(session.session_id)
                
                if not resume_content:
                    # 尝试从 demo_user 目录读取
                    resume_content = self._load_user_resume("demo_user")
                
                if resume_content:
                    session.resume_content = resume_content
                    print(f"[RouterAgent] 简历读取成功，长度: {len(resume_content)} 字符")
                    
                    # 返回消息并触发优化流程
                    return {
                        "type": "start_optimization",
                        "content": f"✅ 已选择岗位：**{selected['title']}** @ {selected['company']}\n\n📄 已自动读取您的简历，正在启动优化流程...",
                        "data": {
                            "stage": session.stage.value,
                            "selected_job": selected,
                            "resume_loaded": True,
                            "resume_length": len(resume_content)
                        },
                        # 触发Orchestrator执行优化流程
                        "trigger_workflow": True,
                        "workflow_params": {
                            "task_id": session.session_id,
                            "resume_raw": resume_content,
                            "target_jd": selected,
                            "jd_list": session.search_results
                        }
                    }
                else:
                    print(f"[RouterAgent] 未找到简历文件")
                    # 没有简历，提示用户上传
                    session.stage = ConversationStage.READY_TO_OPTIMIZE
                    return {
                        "type": "selection_prompt",
                        "content": f"✅ 已选择岗位：**{selected['title']}** @ {selected['company']}\n\n💡 未找到您的简历文件，请先上传简历。",
                        "data": {
                            "stage": session.stage.value,
                            "selected_job": selected,
                            "need_resume": True
                        }
                    }
            else:
                return {
                    "type": "message",
                    "content": "未找到该岗位，请重新选择",
                    "data": {"stage": session.stage.value}
                }
        else:
            return {
                "type": "message",
                "content": "请从左侧岗位列表中选择一个目标岗位，或者告诉我你想找其他类型的岗位。",
                "data": {"stage": session.stage.value}
            }
    
    def _load_user_resume(self, session_id: str) -> str:
        """
        加载用户上传的简历文件
        从 storage/original/{user_id}/ 目录读取最新的简历文件
        """
        try:
            from backend.utils.file_storage import get_storage_manager
            import os
            
            storage = get_storage_manager()
            print(f"[ResumeLoader] 尝试加载简历，session_id: {session_id}")
            print(f"[ResumeLoader] storage.original_dir: {storage.original_dir}")
            
            # 首先尝试 session_id 目录
            user_dir = storage.original_dir / session_id
            print(f"[ResumeLoader] 检查目录1: {user_dir}, exists: {user_dir.exists()}")
            
            if not user_dir.exists():
                # 尝试 demo_user 目录
                user_dir = storage.original_dir / "demo_user"
                print(f"[ResumeLoader] 检查目录2: {user_dir}, exists: {user_dir.exists()}")
            
            if not user_dir.exists():
                print(f"[ResumeLoader] 未找到用户目录")
                return ""
            
            # 列出目录中的所有文件
            all_files = list(user_dir.iterdir())
            print(f"[ResumeLoader] 目录中的文件: {[f.name for f in all_files]}")
            
            # 获取最新的简历文件
            resume_files = sorted(
                [f for f in all_files if f.suffix.lower() in ['.docx', '.doc', '.pdf', '.txt']],
                key=lambda x: x.stat().st_mtime,
                reverse=True
            )
            
            print(f"[ResumeLoader] 找到的简历文件: {[f.name for f in resume_files]}")
            
            if not resume_files:
                print(f"[ResumeLoader] 未找到简历文件")
                return ""
            
            latest_resume = resume_files[0]
            print(f"[ResumeLoader] 正在读取: {latest_resume}")
            
            # 提取文本内容
            ext = latest_resume.suffix.lower()
            content = ""
            
            if ext in ['.docx', '.doc']:
                try:
                    from docx import Document
                    doc = Document(str(latest_resume))
                    content = '\n'.join([para.text for para in doc.paragraphs])
                    print(f"[ResumeLoader] docx 读取成功，长度: {len(content)}")
                except Exception as e:
                    print(f"[ResumeLoader] docx 读取失败: {e}")
                    return ""
            elif ext == '.pdf':
                try:
                    import PyPDF2
                    text = []
                    with open(str(latest_resume), 'rb') as f:
                        reader = PyPDF2.PdfReader(f)
                        for page in reader.pages:
                            text.append(page.extract_text())
                    content = '\n'.join(text)
                    print(f"[ResumeLoader] pdf 读取成功，长度: {len(content)}")
                except Exception as e:
                    print(f"[ResumeLoader] pdf 读取失败: {e}")
                    return ""
            elif ext == '.txt':
                try:
                    with open(str(latest_resume), 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    print(f"[ResumeLoader] txt 读取成功，长度: {len(content)}")
                except Exception as e:
                    print(f"[ResumeLoader] txt 读取失败: {e}")
                    return ""
            
            return content
        except Exception as e:
            print(f"[ResumeLoader] 加载简历出错: {e}")
            import traceback
            traceback.print_exc()
            return ""
    
    async def _handle_ready_to_optimize(self, session: SessionState, message: str) -> Dict[str, Any]:
        """处理准备优化阶段"""
        if len(message) > 50:
            session.resume_content = message
            session.stage = ConversationStage.OPTIMIZING
            
            return {
                "type": "ready",
                "content": "收到你的简历！现在开始优化流程，请稍候...",
                "data": {
                    "stage": session.stage.value,
                    "selected_job": session.selected_job,
                    "resume_length": len(message)
                }
            }
        else:
            return {
                "type": "message",
                "content": "请提供你的完整简历内容，以便我为你优化。",
                "data": {"stage": session.stage.value}
            }
    
    async def _handle_chat(self, session: SessionState, message: str) -> Dict[str, Any]:
        """处理闲聊"""
        if self.glm:
            try:
                response = await self.glm.asimple_chat(
                    self.SYSTEM_PROMPT,
                    f"用户说：{message}\n请友好地回复。"
                )
                # 提取纯文本内容
                response = extract_content_from_glm_response(response)
                return {
                    "type": "message",
                    "content": response,
                    "data": {"stage": session.stage.value}
                }
            except Exception as e:
                print(f"GLM error: {e}")
        
        return {
            "type": "message",
            "content": "我在听，有什么可以帮你的吗？",
            "data": {"stage": session.stage.value}
        }
    
    def get_session_state(self, session_id: str) -> Optional[Dict]:
        """获取会话状态（供外部查询）"""
        session = self.get_session(session_id)
        if session:
            return session.to_dict()
        return None


# 全局路由Agent实例
router_agent = RouterAgent()
