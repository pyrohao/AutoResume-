"""
提示词配置模块
提供LangGPT风格的结构化提示词
"""
import os
import yaml
from typing import Dict, Any


def load_prompt(agent_name: str) -> Dict[str, Any]:
    """加载Agent的提示词配置"""
    prompt_path = os.path.join(os.path.dirname(__file__), f"{agent_name}_prompt.yaml")
    
    if os.path.exists(prompt_path):
        with open(prompt_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    
    return {}


def build_system_prompt(prompt_config: Dict[str, Any]) -> str:
    """从LangGPT配置构建系统提示词"""
    if not prompt_config:
        return ""
    
    sections = []
    
    # Role
    role = prompt_config.get("role", {})
    sections.append(f"# {role.get('name', 'AI Assistant')}")
    sections.append(f"{role.get('description', '')}")
    
    # Skills
    skills = prompt_config.get("skills", [])
    if skills:
        sections.append("\n## 技能")
        for skill in skills:
            sections.append(f"- {skill}")
    
    # Rules
    rules = prompt_config.get("rules", [])
    if rules:
        sections.append("\n## 规则")
        for rule in rules:
            sections.append(f"- {rule}")
    
    # Constraints
    constraints = prompt_config.get("constraints", {})
    hard_constraints = constraints.get("hard_constraints", [])
    if hard_constraints:
        sections.append("\n## 硬性约束")
        for constraint in hard_constraints:
            sections.append(f"- {constraint}")
    
    # Workflow
    workflow = prompt_config.get("workflow", [])
    if workflow:
        sections.append("\n## 工作流程")
        for i, step in enumerate(workflow, 1):
            sections.append(f"{i}. {step.get('name', '')}: {step.get('description', '')}")
    
    # Output Format
    output_format = prompt_config.get("output_format", "")
    if output_format:
        sections.append(f"\n## 输出格式\n{output_format}")
    
    return "\n".join(sections)


# 预加载所有提示词
JD_ANALYZER_PROMPT = load_prompt("jd_analyzer")
RESUME_OPTIMIZER_PROMPT = load_prompt("resume_optimizer")
RESUME_REVIEWER_PROMPT = load_prompt("resume_reviewer")
JOB_SUBMITTER_PROMPT = load_prompt("job_submitter")

__all__ = [
    "load_prompt",
    "build_system_prompt",
    "JD_ANALYZER_PROMPT",
    "RESUME_OPTIMIZER_PROMPT",
    "RESUME_REVIEWER_PROMPT",
    "JOB_SUBMITTER_PROMPT",
]
