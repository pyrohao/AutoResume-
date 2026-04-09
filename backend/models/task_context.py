from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
from .state import TaskState, ReviewResult


class JobJD(BaseModel):
    """岗位JD模型"""
    id: str = Field(default="", description="岗位ID")
    title: str = Field(default="", description="岗位标题")
    company: str = Field(default="", description="公司名称")
    salary: str = Field(default="", description="薪资范围")
    location: str = Field(default="", description="工作地点")
    requirement: str = Field(default="", description="任职要求")
    description: str = Field(default="", description="职位描述")
    deadline: str = Field(default="", description="截止日期")
    url: str = Field(default="", description="详情页链接")
    match_score: Optional[float] = Field(default=None, description="匹配度分数")


class Suggestion(BaseModel):
    """分析建议模型"""
    category: str = Field(default="", description="建议类别：技能/经验/描述/格式")
    content: str = Field(default="", description="建议内容")
    priority: str = Field(default="medium", description="优先级：high/medium/low")


class MatchResult(BaseModel):
    """岗位匹配结果模型"""
    job_id: str = Field(default="", description="岗位ID")
    score: float = Field(default=0.0, description="匹配度分数 0-100")
    reason: str = Field(default="", description="匹配原因")
    suggestion: str = Field(default="", description="投递建议")


class ReviewFeedback(BaseModel):
    """审核反馈模型"""
    result: ReviewResult = Field(default=ReviewResult.REJECT, description="审核结果")
    score: int = Field(default=0, ge=0, le=100, description="内容质量评分")
    issues: List[str] = Field(default_factory=list, description="问题列表")
    suggestions: List[str] = Field(default_factory=list, description="改进建议")
    retry_count: int = Field(default=0, ge=0, description="重试次数")


class TaskContext(BaseModel):
    """
    TaskContext 全局上下文模型
    所有Agent间通信都传递这一个对象
    """
    # 基础信息
    taskId: str = Field(..., description="任务ID")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")

    # 简历相关
    resumeRaw: str = Field(default="", description="原始简历内容")
    resumeOptimized: str = Field(default="", description="优化后简历内容")
    resume_structured: Optional[Dict[str, Any]] = Field(default=None, description="结构化简历数据")

    # JD相关
    jdList: List[JobJD] = Field(default_factory=list, description="所有岗位JD列表")
    target_jd: Optional[JobJD] = Field(default=None, description="当前目标JD")

    # 分析建议
    suggestions: List[Suggestion] = Field(default_factory=list, description="分析建议列表")

    # 审核结果
    reviewResult: Optional[ReviewFeedback] = Field(default=None, description="审核结果")

    # 匹配结果
    matchResult: List[MatchResult] = Field(default_factory=list, description="岗位匹配度列表")

    # 当前状态
    currentState: TaskState = Field(default=TaskState.INIT, description="当前状态")

    # 经历底座（真实性保护）
    fact_base: Dict[str, Any] = Field(default_factory=dict, description="经历底座：用户真实经历库")

    # 动态提示词注入
    dynamic_prompt: str = Field(default="", description="动态系统提示词（用于审核驳回后的提示词调整）")

    # 错误信息
    error_message: Optional[str] = Field(default=None, description="错误信息")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

    def update_state(self, new_state: TaskState) -> bool:
        """更新任务状态"""
        from .state import can_transition
        if can_transition(self.currentState, new_state):
            self.currentState = new_state
            self.updated_at = datetime.now()
            return True
        return False

    def add_suggestion(self, category: str, content: str, priority: str = "medium"):
        """添加分析建议"""
        self.suggestions.append(Suggestion(
            category=category,
            content=content,
            priority=priority
        ))
        self.updated_at = datetime.now()

    def set_review_result(self, result: ReviewFeedback):
        """设置审核结果"""
        self.reviewResult = result
        self.updated_at = datetime.now()

    def add_match_result(self, match: MatchResult):
        """添加匹配结果"""
        self.matchResult.append(match)
        self.updated_at = datetime.now()

    def update_dynamic_prompt(self, prompt: str):
        """更新动态提示词"""
        self.dynamic_prompt = prompt
        self.updated_at = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return self.model_dump()

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaskContext":
        """从字典创建"""
        return cls(**data)
