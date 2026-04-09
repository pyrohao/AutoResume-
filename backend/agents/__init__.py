"""
LangGraph Agent 系统
提供完整的简历优化工作流
"""

# 基础Agent类（向后兼容）
from .base_agent import BaseAgent
from .jd_match_analyzer import JDMatchAnalyzer, AnalysisResult
from .resume_optimizer import ResumeOptimizer
from .resume_reviewer import ResumeReviewer
from .job_submitter import JobSubmitter

# LangGraph 新架构
from .langgraph_state import AgentState, create_initial_state
from .langgraph_nodes import (
    initialize_node,
    jd_analyzer_node,
    resume_optimizer_node,
    resume_reviewer_node,
    job_submitter_node,
    error_handler_node,
)
from .langgraph_workflow import (
    create_resume_optimization_graph,
    compile_workflow,
    resume_optimization_app,
    should_continue_or_retry,
)

__all__ = [
    # 基础Agent（向后兼容）
    "BaseAgent",
    "JDMatchAnalyzer",
    "AnalysisResult",
    "ResumeOptimizer",
    "ResumeReviewer",
    "JobSubmitter",
    
    # LangGraph 状态
    "AgentState",
    "create_initial_state",
    
    # LangGraph 节点
    "initialize_node",
    "jd_analyzer_node",
    "resume_optimizer_node",
    "resume_reviewer_node",
    "job_submitter_node",
    "error_handler_node",
    
    # LangGraph 工作流
    "create_resume_optimization_graph",
    "compile_workflow",
    "resume_optimization_app",
    "should_continue_or_retry",
]
