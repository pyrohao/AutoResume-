import uuid
import asyncio
from typing import Dict, Optional, Callable, Any
from datetime import datetime

from backend.models import (
    TaskContext,
    TaskState,
    ReviewResult,
    ReviewFeedback,
    can_transition,
)
from backend.agents import (
    JDMatchAnalyzer,
    ResumeOptimizer,
    ResumeReviewer,
    JobSubmitter,
)


class Orchestrator:
    """
    Orchestrator 编排中心
    全局任务生命周期管理者、状态机持有者、唯一调度入口
    """

    def __init__(self):
        self.tasks: Dict[str, TaskContext] = {}
        self.agents = {
            "jd_match_analyzer": JDMatchAnalyzer(),
            "resume_optimizer": ResumeOptimizer(),
            "resume_reviewer": ResumeReviewer(),
            "job_submitter": JobSubmitter(),
        }
        self.max_review_retries = 3

    def create_task(self, resume_raw: str, jd_list: list) -> TaskContext:
        """创建新任务"""
        task_id = str(uuid.uuid4())
        context = TaskContext(
            taskId=task_id,
            resumeRaw=resume_raw,
            jdList=jd_list,
            currentState=TaskState.INIT,
        )
        self.tasks[task_id] = context
        return context

    def get_task(self, task_id: str) -> Optional[TaskContext]:
        """获取任务上下文"""
        return self.tasks.get(task_id)

    async def run_task(self, task_id: str) -> TaskContext:
        """运行完整任务流程"""
        context = self.get_task(task_id)
        if not context:
            raise ValueError(f"Task {task_id} not found")

        try:
            # Step 1: 分析阶段
            await self._run_analysis(context)

            # Step 2: 优化阶段（可能循环）
            await self._run_optimization_loop(context)

            # Step 3: 匹配阶段
            await self._run_matching(context)

        except Exception as e:
            context.error_message = str(e)
            context.update_state(TaskState.FAILED)
            raise

        return context

    async def _run_analysis(self, context: TaskContext):
        """执行分析阶段"""
        self._transition_state(context, TaskState.ANALYZING)

        analyzer = self.agents["jd_match_analyzer"]
        result = await analyzer.analyze(context)

        # 更新上下文
        context.suggestions = result.suggestions
        context.target_jd = result.target_jd

        self._transition_state(context, TaskState.ANALYZED)

    async def _run_optimization_loop(self, context: TaskContext):
        """执行优化循环（支持审核驳回后重新优化）"""
        retry_count = 0

        while retry_count < self.max_review_retries:
            # 优化阶段
            self._transition_state(context, TaskState.OPTIMIZING)

            optimizer = self.agents["resume_optimizer"]
            optimized_resume = await optimizer.optimize(context)

            context.resumeOptimized = optimized_resume
            self._transition_state(context, TaskState.OPTIMIZED)

            # 审核阶段
            self._transition_state(context, TaskState.REVIEWING)

            reviewer = self.agents["resume_reviewer"]
            review_result = await reviewer.review(context)

            context.set_review_result(review_result)

            if review_result.result == ReviewResult.PASS:
                self._transition_state(context, TaskState.REVIEW_PASSED)
                return
            else:
                # 审核未通过，检查重试次数
                retry_count += 1
                review_result.retry_count = retry_count

                if retry_count >= self.max_review_retries:
                    # 触发人工介入
                    context.error_message = f"审核未通过，已达到最大重试次数({self.max_review_retries})，需要人工介入"
                    context.update_state(TaskState.FAILED)
                    raise Exception(context.error_message)

                # 更新动态提示词，准备重新优化
                context.update_dynamic_prompt(
                    self._build_retry_prompt(review_result)
                )
                self._transition_state(context, TaskState.REVIEW_REJECTED)

    async def _run_matching(self, context: TaskContext):
        """执行匹配阶段"""
        self._transition_state(context, TaskState.MATCHING)

        submitter = self.agents["job_submitter"]
        match_results = await submitter.match(context)

        context.matchResult = match_results
        self._transition_state(context, TaskState.MATCH_FINISHED)

    def _transition_state(self, context: TaskContext, new_state: TaskState):
        """状态转换"""
        if not can_transition(context.currentState, new_state):
            raise ValueError(
                f"Invalid state transition from {context.currentState} to {new_state}"
            )
        context.update_state(new_state)

    def _build_retry_prompt(self, review_result: ReviewFeedback) -> str:
        """构建重试提示词"""
        prompt = "上一轮优化未通过审核，请重点关注以下问题：\n"
        for issue in review_result.issues:
            prompt += f"- {issue}\n"
        prompt += "\n改进建议：\n"
        for suggestion in review_result.suggestions:
            prompt += f"- {suggestion}\n"
        return prompt

    async def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """获取任务状态"""
        context = self.get_task(task_id)
        if not context:
            return {"error": "Task not found"}

        return {
            "task_id": context.taskId,
            "state": context.currentState.value,
            "created_at": context.created_at.isoformat(),
            "updated_at": context.updated_at.isoformat(),
            "suggestions_count": len(context.suggestions),
            "review_result": context.reviewResult.result.value if context.reviewResult else None,
            "retry_count": context.reviewResult.retry_count if context.reviewResult else 0,
            "match_count": len(context.matchResult),
            "error": context.error_message,
        }

    async def get_task_result(self, task_id: str) -> Dict[str, Any]:
        """获取任务结果"""
        context = self.get_task(task_id)
        if not context:
            return {"error": "Task not found"}

        if context.currentState != TaskState.MATCH_FINISHED:
            return {
                "error": f"Task not finished, current state: {context.currentState.value}"
            }

        return {
            "task_id": context.taskId,
            "optimized_resume": context.resumeOptimized,
            "match_results": [
                {
                    "job_id": m.job_id,
                    "score": m.score,
                    "reason": m.reason,
                    "suggestion": m.suggestion,
                }
                for m in context.matchResult
            ],
            "recommendations": self._build_recommendations(context),
        }

    def _build_recommendations(self, context: TaskContext) -> list:
        """构建投递建议列表"""
        recommendations = []
        sorted_matches = sorted(
            context.matchResult,
            key=lambda x: x.score,
            reverse=True
        )

        for match in sorted_matches[:10]:  # 取前10个
            job = next(
                (j for j in context.jdList if j.id == match.job_id),
                None
            )
            if job:
                recommendations.append({
                    "job_title": job.title,
                    "company": job.company,
                    "match_score": match.score,
                    "suggestion": match.suggestion,
                    "url": job.url,
                })

        return recommendations
