from typing import List, Optional
from dataclasses import dataclass
from backend.models import TaskContext, Suggestion, JobJD
from .base_agent import BaseAgent


@dataclass
class AnalysisResult:
    """分析结果"""
    suggestions: List[Suggestion]
    target_jd: Optional[JobJD]
    missing_skills: List[str]
    optimization_directions: List[str]


class JDMatchAnalyzer(BaseAgent):
    """
    JDMatchAnalyzer - JD匹配分析智能体
    输入：用户简历 + 岗位JD集合
    输出：简历与JD差异点、缺失项、优化方向
    约束：仅分析，不修改内容
    """

    def __init__(self):
        super().__init__("JDMatchAnalyzer")

    async def analyze(self, context: TaskContext) -> AnalysisResult:
        """执行分析"""
        self.log("开始分析简历与JD匹配度...")

        resume = context.resumeRaw
        jd_list = context.jdList

        if not jd_list:
            raise ValueError("JD列表为空")

        # 找到最匹配的JD
        target_jd = self._find_best_match_jd(resume, jd_list)

        # 分析差异点
        missing_skills = self._extract_missing_skills(resume, target_jd)

        # 生成优化方向
        optimization_directions = self._generate_optimization_directions(
            resume, target_jd, missing_skills
        )

        # 构建建议列表
        suggestions = self._build_suggestions(missing_skills, optimization_directions)

        self.log(f"分析完成，找到 {len(suggestions)} 条建议")

        return AnalysisResult(
            suggestions=suggestions,
            target_jd=target_jd,
            missing_skills=missing_skills,
            optimization_directions=optimization_directions,
        )

    def _find_best_match_jd(self, resume: str, jd_list: List[JobJD]) -> JobJD:
        """找到最匹配的JD（简化版：基于关键词匹配）"""
        resume_lower = resume.lower()
        best_jd = jd_list[0]
        best_score = 0

        for jd in jd_list:
            score = 0
            jd_text = f"{jd.title} {jd.description} {jd.requirement}".lower()

            # 计算关键词匹配度
            resume_words = set(resume_lower.split())
            jd_words = set(jd_text.split())

            if resume_words:
                common_words = resume_words & jd_words
                score = len(common_words) / len(resume_words)

            if score > best_score:
                best_score = score
                best_jd = jd

        return best_jd

    def _extract_missing_skills(self, resume: str, jd: JobJD) -> List[str]:
        """提取缺失的技能"""
        missing = []

        # 常见技能关键词
        common_skills = [
            "python", "java", "go", "c++", "javascript", "typescript",
            "react", "vue", "angular", "node.js", "django", "flask",
            "spring", "mysql", "postgresql", "mongodb", "redis",
            "docker", "kubernetes", "aws", "aliyun", "linux",
            "git", "ci/cd", "microservices", "restful api",
        ]

        resume_lower = resume.lower()
        jd_text = f"{jd.requirement} {jd.description}".lower()

        for skill in common_skills:
            if skill in jd_text and skill not in resume_lower:
                missing.append(skill)

        return missing[:10]  # 最多返回10个

    def _generate_optimization_directions(
        self, resume: str, jd: JobJD, missing_skills: List[str]
    ) -> List[str]:
        """生成优化方向"""
        directions = []

        # 基于JD要求生成方向
        if missing_skills:
            directions.append(f"补充相关技能：{', '.join(missing_skills[:5])}")

        # 检查项目经历
        if "项目" not in resume or len(resume) < 500:
            directions.append("丰富项目经历描述，突出技术难点和成果")

        # 检查量化成果
        if "%" not in resume and "提升" not in resume:
            directions.append("添加量化指标，如性能提升百分比、用户增长数等")

        # 检查技术栈匹配
        jd_tech = self._extract_tech_stack(jd.description)
        if jd_tech:
            directions.append(f"强调与岗位相关的技术栈：{', '.join(jd_tech[:3])}")

        return directions

    def _extract_tech_stack(self, text: str) -> List[str]:
        """提取技术栈"""
        tech_keywords = [
            "python", "java", "go", "rust", "c++", "javascript",
            "react", "vue", "django", "spring", "mysql", "redis",
            "kafka", "elasticsearch", "docker", "k8s",
        ]
        found = []
        text_lower = text.lower()
        for tech in tech_keywords:
            if tech in text_lower:
                found.append(tech)
        return found

    def _build_suggestions(
        self, missing_skills: List[str], directions: List[str]
    ) -> List[Suggestion]:
        """构建建议列表"""
        suggestions = []

        # 技能建议
        if missing_skills:
            suggestions.append(Suggestion(
                category="技能",
                content=f"建议补充以下技能：{', '.join(missing_skills)}",
                priority="high" if len(missing_skills) > 3 else "medium",
            ))

        # 经验建议
        for direction in directions:
            if "项目" in direction:
                suggestions.append(Suggestion(
                    category="经验",
                    content=direction,
                    priority="high",
                ))
            elif "量化" in direction:
                suggestions.append(Suggestion(
                    category="描述",
                    content=direction,
                    priority="medium",
                ))
            else:
                suggestions.append(Suggestion(
                    category="技能",
                    content=direction,
                    priority="medium",
                ))

        return suggestions

    async def execute(self, context: TaskContext) -> AnalysisResult:
        """基类要求的execute方法"""
        return await self.analyze(context)
