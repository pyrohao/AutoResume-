"""
简历优化Orchestrator
负责协调Agent执行，向前端发送进度和结果

优化点：
1. 传递Agent详细输出结果而非简单日志
2. 多维度评分展示
3. 结构化数据供前端渲染
"""
import asyncio
from typing import Dict, Any, Optional, Callable
from datetime import datetime
import time

from backend.agents.langgraph_state import create_initial_state, AgentState
from backend.agents.langgraph_nodes import (
    initialize_node,
    jd_analyzer_node,
    resume_optimizer_node,
    resume_reviewer_node,
    job_submitter_node,
)
from backend.models import TaskState


class OptimizationOrchestrator:
    """优化流程协调器 - 增强版"""
    
    def __init__(self, session_id: str, progress_callback: Optional[Callable] = None):
        """
        初始化协调器
        
        Args:
            session_id: 会话ID
            progress_callback: 进度回调函数，用于向前端发送消息
        """
        self.session_id = session_id
        self.progress_callback = progress_callback
        self.state: Optional[AgentState] = None
        self.start_time: Optional[datetime] = None
    
    async def _send_progress(self, step: str, content: str, data: Dict[str, Any] = None):
        """发送进度更新到前端"""
        if self.progress_callback:
            await self.progress_callback({
                "type": "optimization_progress",
                "step": step,
                "content": content,
                "data": data or {},
                "timestamp": datetime.now().isoformat()
            })
    
    async def _send_agent_result(self, agent_name: str, result: Dict[str, Any], display_data: Dict[str, Any] = None):
        """
        发送Agent执行结果到前端
        
        Args:
            agent_name: Agent名称
            result: Agent原始结果
            display_data: 供前端展示的结构化数据
        """
        if self.progress_callback:
            await self.progress_callback({
                "type": "agent_result",
                "agent": agent_name,
                "result": result,
                "display_data": display_data or {},
                "timestamp": datetime.now().isoformat()
            })
    
    async def _send_agent_card(self, card_type: str, title: str, data: Dict[str, Any]):
        """
        发送Agent结果卡片到前端
        用于展示结构化的Agent输出
        """
        if self.progress_callback:
            await self.progress_callback({
                "type": "agent_card",
                "card_type": card_type,
                "title": title,
                "data": data,
                "timestamp": datetime.now().isoformat()
            })

    async def run(self, resume_raw: str, target_jd: Dict[str, Any], 
                  jd_list: list) -> Dict[str, Any]:
        """
        运行完整的优化流程
        
        Args:
            resume_raw: 原始简历内容
            target_jd: 目标岗位JD
            jd_list: 岗位列表
            
        Returns:
            最终结果
        """
        self.start_time = datetime.now()
        
        # 1. 初始化
        await self._send_progress(
            "init", 
            "🚀 启动简历优化流程",
            {"resume_length": len(resume_raw), "target_job": target_jd.get("title")}
        )
        
        self.state = create_initial_state(
            task_id=self.session_id,
            resume_raw=resume_raw,
            jd_list=jd_list
        )
        self.state["target_jd"] = target_jd
        
        # 2. JD分析 - 多维度匹配分析
        await self._send_progress("jd_analyze", "🔍 正在进行多维度匹配分析...")
        
        try:
            analyze_result = await jd_analyzer_node(self.state)
            self.state.update(analyze_result)
            
            # 获取分析结果详情
            analysis_data = analyze_result.get("analysis_result", {})
            dimension_scores = analysis_data.get("dimension_scores", {})
            overall_score = analysis_data.get("overall_match_score", 0)
            suggestions = analysis_data.get("suggestions", [])
            missing_skills = analysis_data.get("missing_skills", [])
            detailed_analysis = analysis_data.get("detailed_analysis", "")
            
            # 发送结构化分析结果卡片
            await self._send_agent_card(
                "jd_analysis",
                "📊 JD匹配分析报告",
                {
                    "overall_score": overall_score,
                    "dimension_scores": dimension_scores,
                    "missing_skills": missing_skills,
                    "suggestions_count": len(suggestions),
                    "detailed_analysis": detailed_analysis[:500] if detailed_analysis else "",
                    "target_jd": {
                        "title": target_jd.get("title", ""),
                        "company": target_jd.get("company", "")
                    }
                }
            )
            
            # 发送详细建议列表
            if suggestions:
                await self._send_agent_card(
                    "suggestions",
                    "💡 优化建议",
                    {
                        "suggestions": suggestions[:5]  # 最多显示5条
                    }
                )
            
            await self._send_progress(
                "jd_analyze_complete",
                f"✅ 匹配分析完成，总体匹配度: {overall_score}分",
                {
                    "overall_score": overall_score,
                    "dimension_scores": dimension_scores,
                    "suggestions_count": len(suggestions),
                    "missing_skills_count": len(missing_skills)
                }
            )
            
        except Exception as e:
            await self._send_progress("error", f"❌ JD分析失败: {str(e)}")
            raise
        
        # 3. 简历优化
        await self._send_progress("optimize", "✨ 正在基于分析结果优化简历...")
        
        try:
            optimize_result = await resume_optimizer_node(self.state)
            self.state.update(optimize_result)
            
            # 获取优化结果详情
            optimization_data = optimize_result.get("optimization_result", {})
            quality_before = optimization_data.get("quality_score_before", 0)
            quality_after = optimization_data.get("quality_score_after", 0)
            improvement_delta = optimization_data.get("improvement_delta", 0)
            improvement_stats = optimization_data.get("improvement_stats", {})
            optimization_summary = optimization_data.get("optimization_summary", {})
            
            # 发送优化结果卡片
            await self._send_agent_card(
                "optimization",
                "📝 简历优化报告",
                {
                    "quality_before": quality_before,
                    "quality_after": quality_after,
                    "improvement_delta": improvement_delta,
                    "improvement_percentage": round((improvement_delta / quality_before * 100), 1) if quality_before > 0 else 0,
                    "improvement_stats": improvement_stats,
                    "keyword_optimizations": optimization_summary.get("keyword_optimizations", []),
                    "quantification_additions": optimization_summary.get("quantification_additions", []),
                    "snapshot_path": optimize_result.get("snapshot_path")
                }
            )
            
            await self._send_progress(
                "optimize_complete",
                f"✅ 简历优化完成，质量提升: {quality_before} → {quality_after} (+{improvement_delta})",
                {
                    "quality_before": quality_before,
                    "quality_after": quality_after,
                    "improvement_delta": improvement_delta,
                    "snapshot_path": optimize_result.get("snapshot_path")
                }
            )
            
        except Exception as e:
            await self._send_progress("error", f"❌ 简历优化失败: {str(e)}")
            raise
        
        # 4. 简历审核 - 多维度审核
        await self._send_progress("review", "📋 正在进行多维度简历审核...")
        
        try:
            review_result = await resume_reviewer_node(self.state)
            self.state.update(review_result)
            
            # 获取审核结果详情
            review_score = review_result.get("review_score", 0)
            review_status = review_result.get("review_result", "PASS")
            review_details = review_result.get("review_details", {})
            dimension_scores = review_details.get("dimension_scores", {})
            review_issues = review_details.get("issues", [])
            review_suggestions = review_details.get("suggestions", [])
            detailed_report = review_details.get("detailed_report", "")
            
            # 发送审核结果卡片
            await self._send_agent_card(
                "review",
                "🔍 简历审核报告",
                {
                    "review_status": review_status,
                    "overall_score": review_score,
                    "dimension_scores": dimension_scores,
                    "issues": review_issues,
                    "suggestions": review_suggestions,
                    "detailed_report": detailed_report[:500] if detailed_report else "",
                    "final_pdf_path": review_result.get("final_pdf_path")
                }
            )
            
            # 发送维度评分详情
            if dimension_scores:
                await self._send_agent_card(
                    "dimension_scores",
                    "📈 多维度评分详情",
                    {
                        "dimension_scores": dimension_scores,
                        "overall_score": review_score
                    }
                )
            
            result_text = "✅ 通过" if review_status == "PASS" else "❌ 需修改"
            
            await self._send_progress(
                "review_complete",
                f"✅ 简历审核完成，分数: {review_score}分 ({result_text})",
                {
                    "review_score": review_score,
                    "review_result": review_status,
                    "dimension_scores": dimension_scores,
                    "issues_count": len(review_issues),
                    "final_pdf_path": review_result.get("final_pdf_path")
                }
            )
            
        except Exception as e:
            await self._send_progress("error", f"❌ 简历审核失败: {str(e)}")
            raise
        
        # 5. 岗位匹配 - 多维度匹配
        await self._send_progress("match", "🎯 正在进行多维度岗位匹配...")
        
        try:
            match_result = await job_submitter_node(self.state)
            self.state.update(match_result)
            
            # 获取匹配结果详情
            match_results = match_result.get("match_results", [])
            match_summary = match_result.get("match_summary", "")
            
            # 处理匹配结果，添加前端展示需要的字段
            display_matches = []
            for match in match_results[:5]:  # 只展示前5个
                display_matches.append({
                    "job_id": match.get("job_id", ""),
                    "job_title": match.get("job_title", ""),
                    "company": match.get("company", ""),
                    "overall_score": match.get("overall_score", 0),
                    "dimension_scores": match.get("dimension_scores", {}),
                    "reason": match.get("reason", ""),
                    "suggestion": match.get("suggestion", ""),
                    "priority": match.get("priority", 0)
                })
            
            # 发送匹配结果卡片
            await self._send_agent_card(
                "job_matching",
                "🎯 岗位匹配报告",
                {
                    "total_matches": len(match_results),
                    "top_matches": display_matches,
                    "summary": match_summary
                }
            )
            
            # 发送推荐岗位列表
            if display_matches:
                await self._send_agent_card(
                    "job_recommendations",
                    "⭐ 推荐岗位",
                    {
                        "recommendations": display_matches[:3]  # 前3个推荐
                    }
                )
            
            await self._send_progress(
                "match_complete",
                f"✅ 匹配分析完成，共分析 {len(match_results)} 个岗位",
                {
                    "match_count": len(match_results),
                    "top_matches": display_matches[:3]
                }
            )
            
        except Exception as e:
            await self._send_progress("error", f"❌ 岗位匹配失败: {str(e)}")
            raise
        
        # 计算总耗时
        duration = (datetime.now() - self.start_time).total_seconds()
        
        # 发送完成消息
        final_result = {
            "current_state": TaskState.MATCH_FINISHED.value,
            "resume_optimized": self.state.get("resume_optimized", ""),
            "review_score": self.state.get("review_score", 0),
            "review_result": self.state.get("review_result"),
            "final_pdf_path": self.state.get("final_pdf_path"),
            "snapshot_path": self.state.get("snapshot_path"),
            "match_results": self.state.get("match_results", []),
            "duration": duration,
            "analysis_result": self.state.get("analysis_result", {}),
            "optimization_result": self.state.get("optimization_result", {}),
            "review_details": self.state.get("review_details", {})
        }
        
        # 发送最终总结卡片
        await self._send_agent_card(
            "final_summary",
            "🎉 简历优化完成总结",
            {
                "duration": duration,
                "overall_match_score": final_result["analysis_result"].get("overall_match_score", 0),
                "quality_improvement": final_result["optimization_result"].get("improvement_delta", 0),
                "review_score": final_result["review_score"],
                "review_result": final_result["review_result"],
                "match_count": len(final_result["match_results"]),
                "final_pdf_path": final_result["final_pdf_path"]
            }
        )
        
        await self._send_progress(
            "complete",
            f"🎉 简历优化流程全部完成！总耗时: {duration:.1f}秒",
            final_result
        )
        
        return final_result
