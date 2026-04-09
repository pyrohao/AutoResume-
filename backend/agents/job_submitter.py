from typing import List
from backend.models import TaskContext, MatchResult, JobJD
from .base_agent import BaseAgent


class JobSubmitter(BaseAgent):
    """
    JobSubmitter - 岗位匹配建议智能体
    输入：优化后简历 + 全部岗位JD
    输出：岗位匹配度分数、排序可投递岗位列表、投递建议
    约束：无浏览器自动化、无真实投递，仅计算与推荐
    """

    def __init__(self):
        super().__init__("JobSubmitter")

    async def match(self, context: TaskContext) -> List[MatchResult]:
        """执行岗位匹配"""
        self.log("开始计算岗位匹配度...")

        optimized_resume = context.resumeOptimized
        jd_list = context.jdList

        if not jd_list:
            self.log("警告：JD列表为空")
            return []

        match_results = []

        for jd in jd_list:
            # 计算匹配度
            score, reason = self._calculate_match_score(optimized_resume, jd)

            # 生成投递建议
            suggestion = self._generate_submission_suggestion(score, jd)

            match_result = MatchResult(
                job_id=jd.id or str(hash(jd.url)),
                score=score,
                reason=reason,
                suggestion=suggestion,
            )
            match_results.append(match_result)

        # 按匹配度排序
        match_results.sort(key=lambda x: x.score, reverse=True)

        self.log(f"匹配完成，共 {len(match_results)} 个岗位")
        return match_results

    def _calculate_match_score(self, resume: str, jd: JobJD) -> tuple:
        """计算简历与JD的匹配度分数"""
        score = 0.0
        reasons = []

        resume_lower = resume.lower()
        jd_text = f"{jd.title} {jd.description} {jd.requirement}".lower()

        # 1. 技能匹配度 (40分)
        skill_score, skill_reason = self._calculate_skill_match(resume_lower, jd_text)
        score += skill_score * 0.4
        if skill_reason:
            reasons.append(skill_reason)

        # 2. 经验匹配度 (30分)
        exp_score, exp_reason = self._calculate_experience_match(resume_lower, jd_text)
        score += exp_score * 0.3
        if exp_reason:
            reasons.append(exp_reason)

        # 3. 学历匹配度 (15分)
        edu_score, edu_reason = self._calculate_education_match(resume_lower, jd_text)
        score += edu_score * 0.15
        if edu_reason:
            reasons.append(edu_reason)

        # 4. 关键词匹配度 (15分)
        keyword_score, keyword_reason = self._calculate_keyword_match(resume_lower, jd_text)
        score += keyword_score * 0.15
        if keyword_reason:
            reasons.append(keyword_reason)

        # 确保分数在0-100之间
        score = max(0, min(100, round(score, 1)))

        reason_text = "；".join(reasons) if reasons else "基础匹配"
        return score, reason_text

    def _calculate_skill_match(self, resume: str, jd_text: str) -> tuple:
        """计算技能匹配度"""
        tech_skills = [
            "python", "java", "go", "rust", "c++", "javascript", "typescript",
            "react", "vue", "angular", "node.js", "django", "flask", "spring",
            "mysql", "postgresql", "mongodb", "redis", "elasticsearch",
            "docker", "kubernetes", "aws", "aliyun", "gcp",
            "git", "ci/cd", "jenkins", "github actions",
            "microservices", "restful api", "grpc", "graphql",
        ]

        matched_skills = []
        jd_skills = []

        for skill in tech_skills:
            if skill in jd_text:
                jd_skills.append(skill)
                if skill in resume:
                    matched_skills.append(skill)

        if not jd_skills:
            return 80, ""

        match_ratio = len(matched_skills) / len(jd_skills) if jd_skills else 0
        score = match_ratio * 100

        if matched_skills:
            reason = f"技能匹配: {', '.join(matched_skills[:5])}"
        else:
            reason = "技能匹配度较低"

        return score, reason

    def _calculate_experience_match(self, resume: str, jd_text: str) -> tuple:
        """计算经验匹配度"""
        score = 70  # 基础分

        # 检查项目经历
        if "项目" in resume and ("负责" in resume or "开发" in resume):
            score += 15

        # 检查实习经历
        if "实习" in resume:
            score += 10

        # 检查工作年限相关
        experience_keywords = ["年经验", "年工作", "year"]
        for keyword in experience_keywords:
            if keyword in resume:
                score += 5
                break

        # 检查是否与JD要求匹配
        if "经验" in jd_text:
            if any(word in resume for word in ["经验", "项目", "实习"]):
                score += 10

        reason = "经验匹配良好" if score >= 70 else "建议补充相关项目经验"
        return min(100, score), reason

    def _calculate_education_match(self, resume: str, jd_text: str) -> tuple:
        """计算学历匹配度"""
        score = 75  # 基础分

        # 学历关键词
        education_levels = {
            "博士": 100,
            "硕士": 90,
            "研究生": 90,
            "本科": 80,
            "大专": 70,
            "专科": 70,
        }

        # 检查简历学历
        resume_edu_level = 0
        for edu, level in education_levels.items():
            if edu in resume:
                resume_edu_level = max(resume_edu_level, level)

        # 检查JD学历要求
        jd_edu_requirement = 0
        for edu, level in education_levels.items():
            if edu in jd_text:
                jd_edu_requirement = max(jd_edu_requirement, level)

        if resume_edu_level > 0 and jd_edu_requirement > 0:
            if resume_edu_level >= jd_edu_requirement:
                score = 100
                reason = f"学历符合要求"
            else:
                score = 60
                reason = f"学历略低于要求"
        elif resume_edu_level > 0:
            score = resume_edu_level
            reason = "学历信息完整"
        else:
            reason = "建议补充学历信息"

        return score, reason

    def _calculate_keyword_match(self, resume: str, jd_text: str) -> tuple:
        """计算关键词匹配度"""
        # 提取JD中的关键词
        jd_words = set(jd_text.split())
        resume_words = set(resume.split())

        # 过滤短词
        jd_words = {w for w in jd_words if len(w) >= 2}
        resume_words = {w for w in resume_words if len(w) >= 2}

        if not jd_words:
            return 80, ""

        # 计算匹配度
        common_words = jd_words & resume_words
        match_ratio = len(common_words) / len(jd_words)

        score = match_ratio * 100

        # 特定关键词加分
        bonus_keywords = ["优化", "性能", "架构", "设计", "团队"]
        for keyword in bonus_keywords:
            if keyword in jd_text and keyword in resume:
                score += 2

        score = min(100, score)

        if score >= 70:
            reason = "关键词匹配度高"
        elif score >= 50:
            reason = "关键词匹配度一般"
        else:
            reason = "建议根据JD调整关键词"

        return score, reason

    def _generate_submission_suggestion(self, score: float, jd: JobJD) -> str:
        """生成投递建议"""
        if score >= 85:
            return f"强烈推荐投递！匹配度{score}%，与{jd.company}的{jd.title}岗位高度匹配"
        elif score >= 70:
            return f"建议投递。匹配度{score}%，符合{jd.title}的基本要求"
        elif score >= 50:
            return f"可以尝试投递。匹配度{score}%，建议针对性优化简历后再投递"
        else:
            return f"匹配度较低({score}%)，建议优先投递其他岗位或大幅优化简历"

    async def execute(self, context: TaskContext) -> List[MatchResult]:
        """基类要求的execute方法"""
        return await self.match(context)
