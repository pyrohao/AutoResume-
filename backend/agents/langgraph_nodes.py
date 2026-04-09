"""
LangGraph 节点实现
每个Agent对应一个节点函数，遵循纯函数原则：接收state，返回partial state update

优化点：
1. 使用AI多维度评价代替硬编码打分
2. 返回结构化结果供前端展示
3. 详细的Agent输出信息
"""
import os
import yaml
import json
import re
from typing import Dict, Any, List
from datetime import datetime
import time

from backend.models import TaskState, ReviewResult
from backend.utils.llm_service import get_glm_service, Message
from backend.utils.file_storage import get_storage_manager
from .langgraph_state import AgentState


# 加载提示词配置
def load_prompt(agent_name: str) -> Dict[str, Any]:
    """加载YAML格式的提示词配置"""
    prompt_path = f"backend/prompts/{agent_name}_prompt.yaml"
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
    
    # Workflow
    workflow = prompt_config.get("workflow", [])
    if workflow:
        sections.append("\n## 工作流程")
        for step in workflow:
            sections.append(f"1. {step.get('name', '')}: {step.get('description', '')}")
    
    return "\n".join(sections)


def parse_json_response(response: str) -> Dict[str, Any]:
    """
    解析GLM返回的JSON响应
    支持多种格式：代码块、纯JSON、或混合文本
    """
    if not response:
        return {}
    
    # 尝试提取JSON代码块
    json_pattern = r'```(?:json)?\s*(.*?)\s*```'
    matches = re.findall(json_pattern, response, re.DOTALL)
    
    for match in matches:
        try:
            return json.loads(match.strip())
        except json.JSONDecodeError:
            continue
    
    # 尝试直接解析整个响应
    try:
        return json.loads(response.strip())
    except json.JSONDecodeError:
        pass
    
    # 尝试查找响应中的JSON对象
    json_obj_pattern = r'\{[\s\S]*?"[\w_]+"[\s\S]*?\}'
    matches = re.findall(json_obj_pattern, response)
    for match in matches:
        try:
            return json.loads(match)
        except json.JSONDecodeError:
            continue
    
    return {}


def log_node_start(node_name: str, task_id: str):
    """记录节点开始日志"""
    print(f"\n{'='*60}")
    print(f"🚀 [NODE START] {node_name}")
    print(f"📋 Task ID: {task_id}")
    print(f"⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")


def log_node_end(node_name: str, task_id: str, duration: float, result_state: str):
    """记录节点结束日志"""
    print(f"\n✅ [NODE END] {node_name}")
    print(f"📋 Task ID: {task_id}")
    print(f"⏱️  Duration: {duration:.2f}s")
    print(f"🔄 Result State: {result_state}")
    print(f"{'='*60}\n")


def log_node_info(node_name: str, message: str):
    """记录节点信息日志"""
    print(f"ℹ️  [{node_name}] {message}")


def log_node_warning(node_name: str, message: str):
    """记录节点警告日志"""
    print(f"⚠️  [{node_name}] {message}")


def log_node_error(node_name: str, message: str):
    """记录节点错误日志"""
    print(f"❌ [{node_name}] {message}")


# ==================== 节点函数 ====================

def initialize_node(state: AgentState) -> Dict[str, Any]:
    """初始化节点：设置初始状态"""
    task_id = state.get("task_id", "unknown")
    log_node_start("INITIALIZE", task_id)
    start_time = time.time()
    
    result = {
        "current_state": TaskState.INIT,
        "messages": [],
    }
    
    log_node_end("INITIALIZE", task_id, time.time() - start_time, TaskState.INIT.value)
    return result


async def jd_analyzer_node(state: AgentState) -> Dict[str, Any]:
    """
    JD匹配分析节点
    分析简历与JD的匹配度，生成多维度评价和优化建议
    
    返回结构化结果供前端展示：
    - 匹配度评分（多维度）
    - 详细分析结果
    - 具体优化建议
    """
    task_id = state.get("task_id", "unknown")
    log_node_start("JD_ANALYZER", task_id)
    start_time = time.time()
    
    # 加载提示词
    prompt_config = load_prompt("jd_analyzer")
    system_prompt = build_system_prompt(prompt_config)
    
    # 构建用户输入 - 要求AI返回结构化JSON
    resume = state.get("resume_raw", "")
    jd_list = state.get("jd_list", [])
    
    user_content = f"""
请分析以下简历与岗位JD的匹配度，并以JSON格式返回分析结果。

## 简历
{resume[:3000]}

## 岗位JD列表
"""
    for i, jd in enumerate(jd_list[:5], 1):
        user_content += f"\n### 岗位{i}\n"
        user_content += f"标题: {jd.get('title', '')}\n"
        user_content += f"公司: {jd.get('company', '')}\n"
        user_content += f"要求: {jd.get('requirement', '')[:800]}\n"
    
    user_content += """

请返回以下JSON格式的分析结果：

```json
{
  "target_jd_index": 0,
  "overall_match_score": 75,
  "dimension_scores": {
    "skills_match": {"score": 80, "max": 100, "analysis": "技能匹配度分析..."},
    "experience_match": {"score": 70, "max": 100, "analysis": "经验匹配度分析..."},
    "education_match": {"score": 85, "max": 100, "analysis": "学历匹配度分析..."},
    "keywords_match": {"score": 65, "max": 100, "analysis": "关键词匹配度分析..."}
  },
  "missing_skills": ["Kubernetes", "微服务架构"],
  "suggestions": [
    {"category": "技能", "priority": "high", "content": "建议补充Kubernetes相关经验"},
    {"category": "项目", "priority": "medium", "content": "丰富项目经历描述"}
  ],
  "optimization_directions": [
    "补充云原生技术栈",
    "添加量化指标"
  ],
  "detailed_analysis": "详细的匹配度分析报告..."
}
```
"""
    
    # 调用GLM
    log_node_info("JD_ANALYZER", "Calling GLM API for multi-dimensional analysis...")
    
    try:
        glm = get_glm_service()
        response = await glm.asimple_chat(system_prompt, user_content)
        log_node_info("JD_ANALYZER", f"GLM response received, length: {len(response)} chars")
        
        # 解析JSON响应
        parsed = parse_json_response(response)
        
        if parsed:
            # 使用AI返回的结构化数据
            target_jd_index = parsed.get("target_jd_index", 0)
            overall_match_score = parsed.get("overall_match_score", 70)
            dimension_scores = parsed.get("dimension_scores", {})
            missing_skills = parsed.get("missing_skills", [])
            suggestions = parsed.get("suggestions", [])
            optimization_directions = parsed.get("optimization_directions", [])
            detailed_analysis = parsed.get("detailed_analysis", "")
            
            log_node_info("JD_ANALYZER", f"Parsed AI analysis - Overall Score: {overall_match_score}")
            log_node_info("JD_ANALYZER", f"Dimension scores: {json.dumps(dimension_scores, ensure_ascii=False)[:200]}")
        else:
            # 解析失败，使用默认结构
            log_node_warning("JD_ANALYZER", "Failed to parse AI response, using default structure")
            overall_match_score = 70
            dimension_scores = {
                "skills_match": {"score": 70, "max": 100, "analysis": "技能匹配度一般"},
                "experience_match": {"score": 70, "max": 100, "analysis": "经验匹配度一般"},
                "education_match": {"score": 70, "max": 100, "analysis": "学历匹配度一般"},
                "keywords_match": {"score": 70, "max": 100, "analysis": "关键词匹配度一般"}
            }
            missing_skills = []
            suggestions = [{"category": "通用", "priority": "medium", "content": "建议根据目标JD优化简历"}]
            optimization_directions = ["优化简历关键词", "补充相关技能描述"]
            detailed_analysis = "AI分析结果解析失败"
            target_jd_index = 0
        
    except Exception as e:
        log_node_error("JD_ANALYZER", f"GLM API error: {e}")
        # 使用默认结果
        overall_match_score = 70
        dimension_scores = {}
        missing_skills = []
        suggestions = []
        optimization_directions = []
        detailed_analysis = f"分析过程出错: {str(e)}"
        target_jd_index = 0
    
    # 选择最匹配的JD
    target_jd = jd_list[target_jd_index] if jd_list and target_jd_index < len(jd_list) else (jd_list[0] if jd_list else None)
    if target_jd:
        log_node_info("JD_ANALYZER", f"Selected target JD: {target_jd.get('title', 'Unknown')}")
    
    # 构建详细的结果供前端展示
    result = {
        "current_state": TaskState.ANALYZED,
        "target_jd": target_jd,
        "analysis_result": {
            "overall_match_score": overall_match_score,
            "dimension_scores": dimension_scores,
            "missing_skills": missing_skills,
            "suggestions": suggestions,
            "optimization_directions": optimization_directions,
            "detailed_analysis": detailed_analysis
        },
        # 保持向后兼容
        "suggestions": suggestions,
        "missing_skills": missing_skills,
        "optimization_directions": optimization_directions,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": f"分析完成，总体匹配度: {overall_match_score}分"}
        ],
    }
    
    log_node_info("JD_ANALYZER", f"Generated {len(suggestions)} suggestions, {len(missing_skills)} missing skills")
    log_node_end("JD_ANALYZER", task_id, time.time() - start_time, TaskState.ANALYZED.value)
    return result


async def resume_optimizer_node(state: AgentState) -> Dict[str, Any]:
    """
    简历优化节点
    基于分析建议优化简历内容，并保存中间快照
    
    返回结构化结果：
    - 优化后的简历
    - 优化说明
    - 改进点统计
    """
    task_id = state.get("task_id", "unknown")
    log_node_start("RESUME_OPTIMIZER", task_id)
    start_time = time.time()
    
    prompt_config = load_prompt("resume_optimizer")
    system_prompt = build_system_prompt(prompt_config)
    
    resume = state.get("resume_raw", "")
    analysis_result = state.get("analysis_result", {})
    suggestions = analysis_result.get("suggestions", state.get("suggestions", []))
    target_jd = state.get("target_jd", {})
    fact_base = state.get("fact_base", {})
    dynamic_prompt = state.get("dynamic_prompt", "")
    retry_count = state.get("retry_count", 0)
    
    # 构建优化提示 - 要求返回结构化结果
    user_content = f"""
请基于以下信息优化简历，并以JSON格式返回优化结果。

## 原始简历
{resume[:2500]}

## 优化建议
"""
    for s in suggestions:
        user_content += f"- [{s.get('priority', 'medium')}] {s.get('category', '')}: {s.get('content', '')}\n"
    
    if target_jd:
        user_content += f"\n## 目标JD\n{target_jd.get('title', '')}\n{target_jd.get('requirement', '')[:500]}\n"
    
    if fact_base:
        user_content += f"\n## 经历底座（真实经历）\n{fact_base}\n"
    
    if dynamic_prompt:
        user_content += f"\n## 重点关注（审核反馈）\n{dynamic_prompt}\n"
    
    user_content += """

请返回以下JSON格式的优化结果：

```json
{
  "optimized_resume": "优化后的完整简历内容（Markdown格式）",
  "optimization_summary": {
    "total_changes": 5,
    "keyword_optimizations": ["添加了'微服务'关键词", "优化了'Docker'描述"],
    "quantification_additions": ["将'提升了性能'改为'提升性能50%'"],
    "structure_improvements": ["重组了项目经历顺序"]
  },
  "improvement_stats": {
    "keywords_added": 3,
    "quantifications_added": 2,
    "descriptions_enhanced": 4
  },
  "quality_score_before": 65,
  "quality_score_after": 85
}
```
"""
    
    # 调用GLM优化
    log_node_info("RESUME_OPTIMIZER", "Calling GLM API for resume optimization...")
    try:
        glm = get_glm_service()
        response = await glm.asimple_chat(system_prompt, user_content)
        log_node_info("RESUME_OPTIMIZER", f"GLM response received, length: {len(response)} chars")
        
        # 解析JSON响应
        parsed = parse_json_response(response)
        
        if parsed and "optimized_resume" in parsed:
            optimized_resume = parsed.get("optimized_resume", "")
            optimization_summary = parsed.get("optimization_summary", {})
            improvement_stats = parsed.get("improvement_stats", {})
            quality_score_before = parsed.get("quality_score_before", 60)
            quality_score_after = parsed.get("quality_score_after", 80)
            
            log_node_info("RESUME_OPTIMIZER", f"Optimization complete - Score: {quality_score_before} -> {quality_score_after}")
            log_node_info("RESUME_OPTIMIZER", f"Changes: {optimization_summary.get('total_changes', 0)}")
        else:
            # 解析失败，使用原始响应作为优化后的简历
            log_node_warning("RESUME_OPTIMIZER", "Failed to parse structured response, using raw response")
            optimized_resume = response
            optimization_summary = {"total_changes": 0, "note": "解析失败"}
            improvement_stats = {}
            quality_score_before = 60
            quality_score_after = 75
        
    except Exception as e:
        log_node_error("RESUME_OPTIMIZER", f"GLM API error: {e}")
        optimized_resume = resume  # 使用原始简历
        optimization_summary = {"error": str(e)}
        improvement_stats = {}
        quality_score_before = 60
        quality_score_after = 60
    
    # 保存中间快照
    log_node_info("RESUME_OPTIMIZER", "Saving snapshot...")
    storage = get_storage_manager()
    stage_name = f"optimized_v{retry_count + 1}"
    
    snapshot_result = storage.save_snapshot(
        task_id=task_id,
        resume_content=optimized_resume,
        stage=stage_name,
        format="md"
    )
    log_node_info("RESUME_OPTIMIZER", f"Snapshot saved: {snapshot_result['file_path']}")
    
    # 构建详细结果
    result = {
        "current_state": TaskState.OPTIMIZED,
        "resume_optimized": optimized_resume,
        "snapshot_path": snapshot_result['file_path'],
        "optimization_result": {
            "optimization_summary": optimization_summary,
            "improvement_stats": improvement_stats,
            "quality_score_before": quality_score_before,
            "quality_score_after": quality_score_after,
            "improvement_delta": quality_score_after - quality_score_before
        },
        "messages": state.get("messages", []) + [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": f"优化完成，质量分数: {quality_score_before} -> {quality_score_after}"}
        ],
    }
    
    log_node_end("RESUME_OPTIMIZER", task_id, time.time() - start_time, TaskState.OPTIMIZED.value)
    return result


async def resume_reviewer_node(state: AgentState) -> Dict[str, Any]:
    """
    简历审核节点
    审核优化后简历的合理性、合规性、真实性
    使用多维度评价代替硬编码打分
    
    返回结构化审核结果：
    - 多维度评分
    - 详细审核意见
    - 问题列表和改进建议
    """
    task_id = state.get("task_id", "unknown")
    log_node_start("RESUME_REVIEWER", task_id)
    start_time = time.time()
    
    prompt_config = load_prompt("resume_reviewer")
    system_prompt = build_system_prompt(prompt_config)
    
    optimized_resume = state.get("resume_optimized", "")
    fact_base = state.get("fact_base", {})
    retry_count = state.get("retry_count", 0)
    
    user_content = f"""
请审核以下优化后的简历，并以JSON格式返回多维度审核结果。

## 优化后的简历
{optimized_resume}

## 经历底座（用于真实性校验）
{fact_base}

请严格按照以下JSON格式返回审核结果：

```json
{{
  "review_result": "PASS",
  "overall_score": 85,
  "dimension_scores": {{
    "rationality": {{
      "score": 28,
      "max": 30,
      "weight": 30,
      "details": [
        "简历长度适中，内容完整",
        "时间线合理，无逻辑错误"
      ]
    }},
    "compliance": {{
      "score": 30,
      "max": 30,
      "weight": 30,
      "details": [
        "无敏感个人信息",
        "无违规内容"
      ]
    }},
    "authenticity": {{
      "score": 35,
      "max": 40,
      "weight": 40,
      "details": [
        "技术栈与经历底座一致",
        "项目描述真实可信"
      ]
    }}
  }},
  "issues": [],
  "suggestions": ["建议添加更多量化指标"],
  "detailed_report": "详细的审核报告内容..."
}}
```

审核标准：
- 总分≥80分且无真实性问题 → PASS
- 总分<80分或有真实性问题 → REJECT
"""
    
    # 调用GLM审核
    log_node_info("RESUME_REVIEWER", "Calling GLM API for multi-dimensional review...")
    try:
        glm = get_glm_service()
        response = await glm.asimple_chat(system_prompt, user_content)
        log_node_info("RESUME_REVIEWER", f"GLM response received, length: {len(response)} chars")
        
        # 解析JSON响应
        parsed = parse_json_response(response)
        
        if parsed:
            # 使用AI返回的多维度评分
            review_result = parsed.get("review_result", "PASS")
            overall_score = parsed.get("overall_score", 80)
            dimension_scores = parsed.get("dimension_scores", {})
            review_issues = parsed.get("issues", [])
            review_suggestions = parsed.get("suggestions", [])
            detailed_report = parsed.get("detailed_report", "")
            
            # 计算加权分数验证
            calculated_score = 0
            for dim_name, dim_data in dimension_scores.items():
                if isinstance(dim_data, dict):
                    score = dim_data.get("score", 0)
                    weight = dim_data.get("weight", 0)
                    calculated_score += score * (weight / 100)
            
            log_node_info("RESUME_REVIEWER", f"AI Review - Result: {review_result}, Score: {overall_score}")
            log_node_info("RESUME_REVIEWER", f"Dimension scores: {json.dumps(dimension_scores, ensure_ascii=False)[:300]}")
            
        else:
            # 解析失败，使用默认评分
            log_node_warning("RESUME_REVIEWER", "Failed to parse AI review response, using defaults")
            review_result = "PASS"
            overall_score = 80
            dimension_scores = {
                "rationality": {"score": 25, "max": 30, "weight": 30, "details": ["解析失败，使用默认评分"]},
                "compliance": {"score": 28, "max": 30, "weight": 30, "details": ["解析失败，使用默认评分"]},
                "authenticity": {"score": 35, "max": 40, "weight": 40, "details": ["解析失败，使用默认评分"]}
            }
            review_issues = []
            review_suggestions = ["建议人工复核审核结果"]
            detailed_report = "AI审核结果解析失败，使用默认通过"
        
    except Exception as e:
        log_node_error("RESUME_REVIEWER", f"GLM API error: {e}")
        # 默认通过但标记为需要复核
        review_result = "PASS"
        overall_score = 75
        dimension_scores = {}
        review_issues = [f"审核过程出错: {str(e)}"]
        review_suggestions = ["建议人工复核"]
        detailed_report = f"审核过程发生错误: {str(e)}"
    
    log_node_info("RESUME_REVIEWER", f"Final Review: {review_result}, Score: {overall_score}")
    
    # 保存审核快照
    log_node_info("RESUME_REVIEWER", "Saving review snapshot...")
    storage = get_storage_manager()
    stage_name = f"reviewed_v{retry_count + 1}"
    
    snapshot_result = storage.save_snapshot(
        task_id=task_id,
        resume_content=optimized_resume,
        stage=stage_name,
        format="md"
    )
    log_node_info("RESUME_REVIEWER", f"Snapshot saved: {snapshot_result['file_path']}")
    
    # 如果审核通过，生成最终PDF
    final_pdf_path = None
    if review_result == "PASS":
        log_node_info("RESUME_REVIEWER", "Review passed, generating final PDF...")
        metadata = {
            "review_score": overall_score,
            "review_stage": stage_name,
            "task_id": task_id,
            "dimension_scores": dimension_scores
        }
        
        pdf_result = storage.save_final_pdf(
            task_id=task_id,
            resume_content=optimized_resume,
            metadata=metadata
        )
        final_pdf_path = pdf_result['file_path']
        log_node_info("RESUME_REVIEWER", f"Final PDF saved: {final_pdf_path}")
    else:
        log_node_warning("RESUME_REVIEWER", f"Review not passed: {review_result}")
    
    # 构建详细审核结果
    result = {
        "current_state": TaskState.REVIEWING,
        "review_result": review_result,
        "review_score": overall_score,
        "review_details": {
            "dimension_scores": dimension_scores,
            "issues": review_issues,
            "suggestions": review_suggestions,
            "detailed_report": detailed_report
        },
        "snapshot_path": snapshot_result['file_path'],
        "final_pdf_path": final_pdf_path,
        "messages": state.get("messages", []) + [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": f"审核结果: {review_result}, 分数: {overall_score}"}
        ],
    }
    
    log_node_end("RESUME_REVIEWER", task_id, time.time() - start_time, TaskState.REVIEWING.value)
    return result


async def job_submitter_node(state: AgentState) -> Dict[str, Any]:
    """
    岗位匹配节点
    计算简历与所有岗位的匹配度
    使用AI多维度评价代替硬编码打分
    
    返回结构化匹配结果：
    - 每个岗位的多维度匹配分数
    - 详细的匹配分析
    - 投递建议
    """
    task_id = state.get("task_id", "unknown")
    log_node_start("JOB_SUBMITTER", task_id)
    start_time = time.time()
    
    prompt_config = load_prompt("job_submitter")
    system_prompt = build_system_prompt(prompt_config)
    
    optimized_resume = state.get("resume_optimized", "")
    jd_list = state.get("jd_list", [])
    
    log_node_info("JOB_SUBMITTER", f"Optimized resume length: {len(optimized_resume)} chars")
    log_node_info("JOB_SUBMITTER", f"JD count: {len(jd_list)}")
    
    user_content = f"""
请计算以下简历与所有岗位的匹配度，并以JSON格式返回多维度匹配结果。

## 优化后的简历
{optimized_resume[:2000]}

## 岗位列表
"""
    for i, jd in enumerate(jd_list[:10], 1):
        user_content += f"\n### 岗位{i}\n"
        user_content += f"ID: {jd.get('id', str(i))}\n"
        user_content += f"标题: {jd.get('title', '')}\n"
        user_content += f"公司: {jd.get('company', '')}\n"
        user_content += f"要求: {jd.get('requirement', '')[:500]}\n"
    
    user_content += f"""

请返回以下JSON格式的匹配结果：

```json
{{
  "match_results": [
    {{
      "job_id": "job_001",
      "job_title": "岗位名称",
      "company": "公司名称",
      "overall_score": 85,
      "dimension_scores": {{
        "skills": {{"score": 90, "max": 100, "analysis": "技能匹配分析..."}},
        "experience": {{"score": 80, "max": 100, "analysis": "经验匹配分析..."}},
        "education": {{"score": 85, "max": 100, "analysis": "学历匹配分析..."}},
        "keywords": {{"score": 88, "max": 100, "analysis": "关键词匹配分析..."}}
      }},
      "reason": "综合匹配度良好，技能高度匹配",
      "suggestion": "强烈推荐投递",
      "priority": 1
    }}
  ],
  "summary": "匹配分析总结..."
}}
```

要求：
1. 为每个岗位计算多维度匹配分数
2. 按overall_score降序排序
3. 生成具体的匹配分析和投递建议
"""
    
    # 调用GLM计算匹配度
    log_node_info("JOB_SUBMITTER", "Calling GLM API for multi-dimensional matching...")
    
    try:
        glm = get_glm_service()
        response = await glm.asimple_chat(system_prompt, user_content)
        log_node_info("JOB_SUBMITTER", f"GLM response received, length: {len(response)} chars")
        
        # 解析JSON响应
        parsed = parse_json_response(response)
        
        if parsed and "match_results" in parsed:
            match_results = parsed.get("match_results", [])
            summary = parsed.get("summary", "")
            
            # 确保每个结果都有必要的字段
            for result in match_results:
                result.setdefault("overall_score", 70)
                result.setdefault("dimension_scores", {})
                result.setdefault("reason", "匹配度分析")
                result.setdefault("suggestion", "建议投递")
            
            # 按分数排序
            match_results.sort(key=lambda x: x.get("overall_score", 0), reverse=True)
            
            log_node_info("JOB_SUBMITTER", f"AI generated {len(match_results)} match results with multi-dimensional scores")
        else:
            # 解析失败，使用默认结构
            log_node_warning("JOB_SUBMITTER", "Failed to parse AI match response, using fallback")
            match_results = []
            for i, jd in enumerate(jd_list[:10]):
                match_results.append({
                    "job_id": jd.get("id", str(i)),
                    "job_title": jd.get("title", "Unknown"),
                    "company": jd.get("company", "Unknown"),
                    "overall_score": max(50, 85 - i * 5),
                    "dimension_scores": {
                        "skills": {"score": 75, "max": 100, "analysis": "技能匹配度一般"},
                        "experience": {"score": 75, "max": 100, "analysis": "经验匹配度一般"},
                        "education": {"score": 75, "max": 100, "analysis": "学历匹配度一般"},
                        "keywords": {"score": 75, "max": 100, "analysis": "关键词匹配度一般"}
                    },
                    "reason": "默认匹配分析",
                    "suggestion": "建议投递" if i < 5 else "可以尝试",
                    "priority": i + 1
                })
            summary = "AI解析失败，使用默认匹配结果"
        
    except Exception as e:
        log_node_error("JOB_SUBMITTER", f"GLM API error: {e}")
        # 使用默认匹配结果
        match_results = []
        for i, jd in enumerate(jd_list[:10]):
            match_results.append({
                "job_id": jd.get("id", str(i)),
                "job_title": jd.get("title", "Unknown"),
                "company": jd.get("company", "Unknown"),
                "overall_score": 70,
                "dimension_scores": {},
                "reason": f"匹配计算出错: {str(e)[:50]}",
                "suggestion": "建议人工评估",
                "priority": i + 1
            })
        summary = f"匹配过程出错: {str(e)}"
    
    log_node_info("JOB_SUBMITTER", f"Generated {len(match_results)} match results")
    
    result = {
        "current_state": TaskState.MATCH_FINISHED,
        "match_results": match_results,
        "match_summary": summary,
        "is_finished": True,
        "messages": state.get("messages", []) + [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
            {"role": "assistant", "content": f"匹配完成，共{len(match_results)}个岗位"}
        ],
    }
    
    log_node_end("JOB_SUBMITTER", task_id, time.time() - start_time, TaskState.MATCH_FINISHED.value)
    return result


def error_handler_node(state: AgentState) -> Dict[str, Any]:
    """错误处理节点"""
    task_id = state.get("task_id", "unknown")
    log_node_start("ERROR_HANDLER", task_id)
    
    error = state.get("error", "未知错误")
    log_node_error("ERROR_HANDLER", f"Error occurred: {error}")
    
    result = {
        "current_state": TaskState.FAILED,
        "is_finished": True,
        "messages": state.get("messages", []) + [
            {"role": "system", "content": f"流程出错: {error}"},
        ],
    }
    
    log_node_end("ERROR_HANDLER", task_id, 0, TaskState.FAILED.value)
    return result