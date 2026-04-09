from typing import List
from backend.models import TaskContext, ReviewResult, ReviewFeedback
from .base_agent import BaseAgent


class ResumeReviewer(BaseAgent):
    """
    ResumeReviewer - 简历审核校验智能体
    输入：优化后简历
    输出：PASS/REJECT + 校验意见
    约束：仅审核内容合理性、合规性、真实性，若审核未通过，由 Orchestrator 将内容传递至 ResumeOptimizer
    """

    def __init__(self):
        super().__init__("ResumeReviewer")

    async def review(self, context: TaskContext) -> ReviewFeedback:
        """执行审核"""
        self.log("开始审核简历...")

        optimized_resume = context.resumeOptimized
        fact_base = context.fact_base

        issues = []
        suggestions = []
        score = 100

        # 1. 内容合理性审核
        rationality_score, rationality_issues = self._check_rationality(optimized_resume)
        issues.extend(rationality_issues)
        score -= len(rationality_issues) * 5

        # 2. 合规性检查
        compliance_score, compliance_issues = self._check_compliance(optimized_resume)
        issues.extend(compliance_issues)
        score -= len(compliance_issues) * 10

        # 3. 真实性校验
        authenticity_score, authenticity_issues = self._check_authenticity(
            optimized_resume, fact_base
        )
        issues.extend(authenticity_issues)
        score -= len(authenticity_issues) * 20  # 真实性问题扣分更多

        # 生成改进建议
        suggestions = self._generate_suggestions(issues)

        # 计算最终分数
        score = max(0, min(100, score))

        # 判定结果：分数>=80且没有真实性问题则通过
        has_authenticity_issues = len(authenticity_issues) > 0
        result = ReviewResult.PASS if (score >= 80 and not has_authenticity_issues) else ReviewResult.REJECT

        feedback = ReviewFeedback(
            result=result,
            score=score,
            issues=issues,
            suggestions=suggestions,
            retry_count=0,
        )

        self.log(f"审核完成: {result.value}, 分数: {score}")
        return feedback

    def _check_rationality(self, resume: str) -> tuple:
        """检查内容合理性"""
        issues = []
        score = 100

        # 检查简历长度
        if len(resume) < 200:
            issues.append("简历内容过短，建议补充更多经历")
            score -= 10

        # 检查是否有明显的逻辑错误
        if "负责负责" in resume or "开发开发" in resume:
            issues.append("存在重复用词，建议修正")
            score -= 5

        # 检查是否有空泛描述
        vague_words = ["等等", "之类", "一些", "很多"]
        for word in vague_words:
            if word in resume:
                issues.append(f"存在空泛描述词汇'{word}'，建议具体化")
                score -= 3
                break

        # 检查时间线合理性
        if resume.count("202") > 10:  # 简单检查是否有过多时间标记
            pass  # 可能需要更复杂的检查

        return score, issues

    def _check_compliance(self, resume: str) -> tuple:
        """检查合规性"""
        issues = []
        score = 100

        # 检查敏感信息
        sensitive_patterns = [
            ("身份证号", "包含身份证号，建议删除"),
            ("银行卡", "包含银行卡信息，建议删除"),
            ("密码", "包含密码信息，建议删除"),
        ]

        for pattern, message in sensitive_patterns:
            if pattern in resume:
                issues.append(message)
                score -= 15

        # 检查政治敏感词
        political_words = ["反动", "颠覆", "暴乱"]
        for word in political_words:
            if word in resume:
                issues.append(f"包含不当词汇'{word}'，建议删除")
                score -= 20

        # 检查歧视性语言
        discriminatory = ["性别要求", "年龄限制", "地域歧视"]
        for word in discriminatory:
            if word in resume:
                issues.append(f"可能包含歧视性内容'{word}'，建议修改")
                score -= 10

        return score, issues

    def _check_authenticity(self, resume: str, fact_base: dict) -> tuple:
        """检查真实性"""
        issues = []
        score = 100

        if not fact_base:
            # 如果没有经历底座，给出警告但不扣分
            return score, issues

        # 检查是否包含经历底座中不存在的技术栈
        resume_lower = resume.lower()

        # 提取简历中的技术栈
        tech_keywords = [
            "python", "java", "go", "rust", "c++", "javascript",
            "react", "vue", "angular", "django", "spring",
            "mysql", "postgresql", "mongodb", "redis",
            "docker", "kubernetes", "aws", "aliyun",
        ]

        resume_tech = set()
        for tech in tech_keywords:
            if tech in resume_lower:
                resume_tech.add(tech)

        # 检查经历底座中的技术栈
        fact_tech = set()
        for key, value in fact_base.items():
            if isinstance(value, str):
                for tech in tech_keywords:
                    if tech in value.lower():
                        fact_tech.add(tech)

        # 找出简历中有但经历底座中没有的技术
        suspicious_tech = resume_tech - fact_tech
        if suspicious_tech:
            issues.append(
                f"简历中包含经历底座未记录的技术栈: {', '.join(suspicious_tech)}"
            )
            score -= 15 * len(suspicious_tech)

        # 检查公司名称真实性
        if "companies" in fact_base:
            fact_companies = [c.lower() for c in fact_base["companies"]]
            # 这里应该提取简历中的公司名称进行比较
            # 简化处理：检查是否有明显的虚构公司名
            suspicious_company_patterns = ["某某", "某", "虚拟", "测试"]
            for pattern in suspicious_company_patterns:
                if pattern in resume:
                    issues.append(f"公司名称可能包含虚构标识'{pattern}'")
                    score -= 20
                    break

        return score, issues

    def _generate_suggestions(self, issues: List[str]) -> List[str]:
        """生成改进建议"""
        suggestions = []

        for issue in issues:
            if "技术栈" in issue:
                suggestions.append("请确保所有技术栈都基于真实项目经历，不要虚构")
            elif "公司" in issue:
                suggestions.append("请使用真实公司名称，避免使用'某某公司'等虚构名称")
            elif "敏感" in issue or "身份证" in issue or "银行卡" in issue:
                suggestions.append("请删除简历中的敏感个人信息")
            elif "空泛" in issue:
                suggestions.append("使用具体数据和案例替代空泛描述")
            elif "重复" in issue:
                suggestions.append("检查并修正重复用词")
            else:
                suggestions.append(f"请修正问题: {issue}")

        # 添加通用建议
        if not any("量化" in s for s in suggestions):
            suggestions.append("建议添加更多量化指标，如'提升性能30%'")

        if not any("关键词" in s for s in suggestions):
            suggestions.append("建议根据目标JD调整关键词匹配度")

        return suggestions

    async def execute(self, context: TaskContext) -> ReviewFeedback:
        """基类要求的execute方法"""
        return await self.review(context)
