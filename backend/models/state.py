from enum import Enum


class TaskState(str, Enum):
    """全局状态定义"""
    INIT = "INIT"  # 任务初始化
    ANALYZING = "ANALYZING"  # 简历-JD差异分析中
    ANALYZED = "ANALYZED"  # 分析完成
    OPTIMIZING = "OPTIMIZING"  # 简历优化中
    OPTIMIZED = "OPTIMIZED"  # 优化完成
    REVIEWING = "REVIEWING"  # 审核中
    REVIEW_PASSED = "REVIEW_PASSED"  # 审核通过
    REVIEW_REJECTED = "REVIEW_REJECTED"  # 审核驳回
    MATCHING = "MATCHING"  # 岗位匹配度计算中
    MATCH_FINISHED = "MATCH_FINISHED"  # 匹配完成（流程结束）
    FAILED = "FAILED"  # 流程失败


class ReviewResult(str, Enum):
    """审核结果"""
    PASS = "PASS"
    REJECT = "REJECT"


# 状态流转规则定义
STATE_TRANSITIONS = {
    TaskState.INIT: [TaskState.ANALYZING, TaskState.FAILED],
    TaskState.ANALYZING: [TaskState.ANALYZED, TaskState.FAILED],
    TaskState.ANALYZED: [TaskState.OPTIMIZING, TaskState.FAILED],
    TaskState.OPTIMIZING: [TaskState.OPTIMIZED, TaskState.FAILED],
    TaskState.OPTIMIZED: [TaskState.REVIEWING, TaskState.FAILED],
    TaskState.REVIEWING: [TaskState.REVIEW_PASSED, TaskState.REVIEW_REJECTED, TaskState.FAILED],
    TaskState.REVIEW_PASSED: [TaskState.MATCHING, TaskState.FAILED],
    TaskState.REVIEW_REJECTED: [TaskState.OPTIMIZING, TaskState.FAILED],  # 审核驳回退回优化
    TaskState.MATCHING: [TaskState.MATCH_FINISHED, TaskState.FAILED],
    TaskState.MATCH_FINISHED: [],  # 终态
    TaskState.FAILED: [],  # 终态
}


def can_transition(from_state: TaskState, to_state: TaskState) -> bool:
    """检查状态是否可以流转"""
    if from_state not in STATE_TRANSITIONS:
        return False
    return to_state in STATE_TRANSITIONS[from_state]


def get_next_states(current_state: TaskState) -> list:
    """获取当前状态可以流转到的所有状态"""
    return STATE_TRANSITIONS.get(current_state, [])
