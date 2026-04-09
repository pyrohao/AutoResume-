"""
LangGraph 工作流构建器
构建完整的简历优化状态图
"""
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from backend.models import TaskState, ReviewResult
from .langgraph_state import AgentState, create_initial_state
from .langgraph_nodes import (
    initialize_node,
    jd_analyzer_node,
    resume_optimizer_node,
    resume_reviewer_node,
    job_submitter_node,
    error_handler_node,
)


def create_resume_optimization_graph() -> StateGraph:
    """
    创建简历优化工作流图
    
    流程: INIT -> ANALYZING -> OPTIMIZING -> REVIEWING -> MATCHING -> FINISHED
                          |           |            |
                          +-----------+------------+
                          (审核不通过时循环，最多3次)
    """
    # 创建工作流
    workflow = StateGraph(AgentState)
    
    # 添加节点
    workflow.add_node("initialize", initialize_node)
    workflow.add_node("jd_analyzer", jd_analyzer_node)
    workflow.add_node("resume_optimizer", resume_optimizer_node)
    workflow.add_node("resume_reviewer", resume_reviewer_node)
    workflow.add_node("job_submitter", job_submitter_node)
    workflow.add_node("error_handler", error_handler_node)
    
    # 设置入口点
    workflow.set_entry_point("initialize")
    
    # 添加边
    workflow.add_edge("initialize", "jd_analyzer")
    workflow.add_edge("jd_analyzer", "resume_optimizer")
    workflow.add_edge("resume_optimizer", "resume_reviewer")
    
    # 审核后的条件边
    workflow.add_conditional_edges(
        "resume_reviewer",
        should_continue_or_retry,
        {
            "job_submitter": "job_submitter",  # 审核通过
            "resume_optimizer": "resume_optimizer",  # 审核不通过，重新优化
            "error_handler": "error_handler",  # 重试次数超限
        }
    )
    
    # 匹配完成后结束
    workflow.add_edge("job_submitter", END)
    workflow.add_edge("error_handler", END)
    
    return workflow


def should_continue_or_retry(state: AgentState) -> str:
    """
    条件路由函数：决定是否继续、重试或报错
    
    Returns:
        - "job_submitter": 审核通过，进入匹配阶段
        - "resume_optimizer": 审核不通过，重新优化
        - "error_handler": 重试次数超限，报错
    """
    review_result = state.get("review_result", "")
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 3)
    
    # 检查是否通过审核
    if review_result == ReviewResult.PASS.value:
        return "job_submitter"
    
    # 检查重试次数
    if retry_count >= max_retries:
        state["error"] = f"审核未通过，已达到最大重试次数({max_retries})，需要人工介入"
        return "error_handler"
    
    # 不通过但还可以重试
    # 更新动态提示词
    review_suggestions = state.get("review_suggestions", [])
    dynamic_prompt = "上一轮优化未通过审核，请重点关注以下问题：\n"
    for suggestion in review_suggestions:
        dynamic_prompt += f"- {suggestion}\n"
    
    state["dynamic_prompt"] = dynamic_prompt
    state["retry_count"] = retry_count + 1
    
    return "resume_optimizer"


def compile_workflow(checkpointer=None) -> StateGraph:
    """
    编译工作流
    
    Args:
        checkpointer: 可选的状态检查点器（用于持久化）
    
    Returns:
        编译后的工作流图
    """
    workflow = create_resume_optimization_graph()
    
    if checkpointer:
        app = workflow.compile(checkpointer=checkpointer)
    else:
        # 使用内存检查点
        memory = MemorySaver()
        app = workflow.compile(checkpointer=memory)
    
    return app


# 创建默认工作流实例
resume_optimization_app = compile_workflow()
