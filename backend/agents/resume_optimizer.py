import os
from typing import Dict, List, Any
from datetime import datetime
from backend.models import TaskContext, Suggestion
from .base_agent import BaseAgent


class ResumeOptimizer(BaseAgent):
    """
    ResumeOptimizer - 简历内容优化智能体
    输入：原始简历 + JD内容 + 分析建议
    输出：结构化/富文本优化后简历，同时txt存档
    约束：不生成PDF、不做格式导出
    """

    def __init__(self, output_dir: str = "./output"):
        super().__init__("ResumeOptimizer")
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    async def optimize(self, context: TaskContext) -> str:
        """执行简历优化"""
        self.log("开始优化简历...")

        resume = context.resumeRaw
        suggestions = context.suggestions
        target_jd = context.target_jd
        dynamic_prompt = context.dynamic_prompt
        fact_base = context.fact_base

        # 构建优化提示
        optimization_prompt = self._build_optimization_prompt(
            resume, suggestions, target_jd, dynamic_prompt, fact_base
        )

        # 执行优化（这里使用模拟优化，实际应调用LLM）
        optimized_resume = self._optimize_resume(
            resume, suggestions, target_jd, fact_base
        )

        # 保存为txt
        self._save_to_txt(context.taskId, optimized_resume)

        self.log("简历优化完成")
        return optimized_resume

    def _build_optimization_prompt(
        self,
        resume: str,
        suggestions: List[Suggestion],
        target_jd: Any,
        dynamic_prompt: str,
        fact_base: Dict[str, Any]
    ) -> str:
        """构建优化提示词"""
        prompt = "你是一位专业的简历优化专家。请根据以下信息优化简历：\n\n"

        # 原始简历
        prompt += "【原始简历】\n"
        prompt += resume[:2000] + "...\n\n" if len(resume) > 2000 else resume + "\n\n"

        # 目标JD
        if target_jd:
            prompt += "【目标岗位JD】\n"
            prompt += f"岗位：{target_jd.title}\n"
            prompt += f"要求：{target_jd.requirement}\n\n"

        # 分析建议
        if suggestions:
            prompt += "【优化建议】\n"
            for s in suggestions:
                prompt += f"- [{s.priority}] {s.category}: {s.content}\n"
            prompt += "\n"

        # 经历底座（真实性约束）
        if fact_base:
            prompt += "【经历底座 - 只能使用以下真实经历】\n"
            for key, value in fact_base.items():
                prompt += f"- {key}: {value}\n"
            prompt += "\n"

        # 动态提示词（审核驳回后的调整）
        if dynamic_prompt:
            prompt += "【重点关注】\n"
            prompt += dynamic_prompt + "\n\n"

        # 约束条件
        prompt += "【约束条件】\n"
        prompt += "1. 只能基于经历底座中的真实经历进行优化\n"
        prompt += "2. 严禁虚构技术栈、公司名或项目经历\n"
        prompt += "3. 优化描述措辞，突出与JD的匹配度\n"
        prompt += "4. 添加量化指标，突出成果\n"
        prompt += "5. 保持简历结构清晰，分模块展示\n"

        return prompt

    def _optimize_resume(
        self,
        resume: str,
        suggestions: List[Suggestion],
        target_jd: Any,
        fact_base: Dict[str, Any]
    ) -> str:
        """
        优化简历内容
        实际项目中这里应该调用LLM API
        """
        # 模拟优化逻辑
        optimized = self._structure_resume(resume)

        # 应用建议
        for suggestion in suggestions:
            if suggestion.category == "技能":
                optimized = self._enhance_skills_section(optimized, suggestion)
            elif suggestion.category == "经验":
                optimized = self._enhance_experience_section(optimized, suggestion)
            elif suggestion.category == "描述":
                optimized = self._enhance_descriptions(optimized, suggestion)

        # 添加JD匹配关键词
        if target_jd:
            optimized = self._inject_jd_keywords(optimized, target_jd)

        return optimized

    def _structure_resume(self, resume: str) -> str:
        """结构化简历"""
        sections = []

        # 提取各模块
        lines = resume.split("\n")
        current_section = []
        section_name = "个人信息"

        for line in lines:
            line_stripped = line.strip()

            # 检测模块标题
            if line_stripped in ["教育经历", "工作经历", "项目经历", "技能", "自我评价"]:
                if current_section:
                    sections.append((section_name, "\n".join(current_section)))
                section_name = line_stripped
                current_section = []
            else:
                current_section.append(line)

        if current_section:
            sections.append((section_name, "\n".join(current_section)))

        # 重组结构化简历
        structured = "=" * 50 + "\n"
        structured += "优化后的简历\n"
        structured += "=" * 50 + "\n\n"

        for section_name, content in sections:
            structured += f"【{section_name}】\n"
            structured += content + "\n\n"

        return structured

    def _enhance_skills_section(self, resume: str, suggestion: Suggestion) -> str:
        """增强技能模块"""
        # 在实际项目中，这里会基于建议优化技能描述
        return resume + f"\n\n[技能优化] {suggestion.content}\n"

    def _enhance_experience_section(self, resume: str, suggestion: Suggestion) -> str:
        """增强经历模块"""
        # 在实际项目中，这里会丰富项目经历描述
        return resume + f"\n\n[经历优化] {suggestion.content}\n"

    def _enhance_descriptions(self, resume: str, suggestion: Suggestion) -> str:
        """增强描述"""
        # 添加量化指标
        return resume + f"\n\n[描述优化] {suggestion.content}\n"

    def _inject_jd_keywords(self, resume: str, target_jd: Any) -> str:
        """注入JD关键词"""
        # 在实际项目中，这里会根据JD要求调整关键词
        keywords = []
        if target_jd.requirement:
            keywords.extend(target_jd.requirement.split()[:5])

        if keywords:
            resume += f"\n\n[JD关键词匹配] 本简历针对以下关键词优化：{', '.join(keywords)}\n"

        return resume

    def _save_to_txt(self, task_id: str, content: str) -> str:
        """保存为txt文件"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"resume_{task_id[:8]}_{timestamp}.txt"
        filepath = os.path.join(self.output_dir, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        self.log(f"简历已保存至: {filepath}")
        return filepath

    async def execute(self, context: TaskContext) -> str:
        """基类要求的execute方法"""
        return await self.optimize(context)
