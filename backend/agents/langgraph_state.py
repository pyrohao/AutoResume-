"""
LangGraph 状态定义
遵循最佳实践：使用TypedDict + Annotated reducer
"""
from typing import TypedDict, Annotated, List, Dict, Any, Optional
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage

from backend.models import TaskState, ReviewResult


class AgentState(TypedDict):
    """
    LangGraph 全局状态
    所有节点共享此状态，通过reducer函数管理更新
    """
    # 任务基础信息
    task_id: str
    current_state: TaskState
    retry_count: int
    max_retries: int
    
    # 简历相关
    resume_raw: str
    resume_optimized: str
    resume_structured: Optional[Dict[str, Any]]
    
    # JD相关
    jd_list: List[Dict[str, Any]]
    target_jd: Optional[Dict[str, Any]]
    
    # 分析结果
    suggestions: List[Dict[str, Any]]
    missing_skills: List[str]
    optimization_directions: List[str]
    
    # 审核结果
    review_result: Optional[str]  # PASS/REJECT
    review_score: int
    review_issues: List[str]
    review_suggestions: List[str]
    
    # 匹配结果
    match_results: List[Dict[str, Any]]
    
    # 经历底座（真实性保护）
    fact_base: Dict[str, Any]
    
    # 动态提示词
    dynamic_prompt: str
    
    # 消息历史（用于LLM交互）
    messages: Annotated[List[BaseMessage], add_messages]
    
    # 错误信息
    error: Optional[str]
    
    # 是否完成
    is_finished: bool


def create_initial_state(task_id: str, resume_raw: str, jd_list: List[Dict]) -> AgentState:
    """创建初始状态"""
    return {
        "task_id": task_id,
        "current_state": TaskState.INIT,
        "retry_count": 0,
        "max_retries": 3,
        "resume_raw": resume_raw,
        "resume_optimized": "",
        "resume_structured": None,
        "jd_list": jd_list,
        "target_jd": None,
        "suggestions": [],
        "missing_skills": [],
        "optimization_directions": [],
        "review_result": None,
        "review_score": 0,
        "review_issues": [],
        "review_suggestions": [],
        "match_results": [],
        "fact_base": {},
        "dynamic_prompt": "",
        "messages": [],
        "error": None,
        "is_finished": False,
    }
