"""
Orchestrator 完整流程测试
使用真实JD数据和模拟简历测试Agent执行流程
"""
import pytest
import asyncio
import json
from datetime import datetime
from typing import Dict, Any
from pathlib import Path
import sys
import os

# 添加backend到路径
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# 添加项目根目录到路径
project_dir = os.path.dirname(backend_dir)
if project_dir not in sys.path:
    sys.path.insert(0, project_dir)

# 注意：不要覆盖环境变量中的真实API key
# 如果环境变量已设置，使用环境变量的值
if not os.environ.get('GLM-APIKEY'):
    os.environ['GLM-APIKEY'] = 'test-api-key'
    print("⚠️  Warning: Using test API key. Set GLM-APIKEY env var for real tests.")
else:
    print(f"✅ Using GLM API key from environment")

# 使用绝对导入
sys.path.insert(0, backend_dir)
from agents.langgraph_state import create_initial_state, AgentState
from agents.langgraph_nodes import (
    initialize_node,
    jd_analyzer_node,
    resume_optimizer_node,
    resume_reviewer_node,
    job_submitter_node,
)
from agents.langgraph_workflow import resume_optimization_app
from models import TaskState, ReviewResult


# ==================== 测试数据 ====================

# 真实JD数据 - Java后端开发工程师 @ 钧誉资产
REAL_JD_DATA = {
    "id": "job_001",
    "title": "Java后端开发工程师",
    "company": "钧誉资产",
    "location": "广东省广州市天河区富力盈泰大厦",
    "salary": "100-200/天",
    "deadline": "2025-11-21 10:36:50",
    "requirement": """任职要求：
1、本科及以上学历，有面向对象、多层架构系统开发应用经验者优先；
2、Java基本功扎实，熟悉Java SE和Java EE技术，掌握Java多线程、线程池等技术，了解常见算法和设计模式，对内存优化有深入理解；
3、熟练掌握Spring、Spring MVC、Mybatis， Redis、Kafka、RabbitMQ等开源框架，有Spring Boot、Spring Cloud开发经验更优；
4、熟悉数据库原理，掌握常用的数据库技术，如Oracle、MySQL。""",
    "description": """工作职责：
1. 参与相关系统的架构设计与核心代码开发，承担Web系统详细设计及模块代码开发；
2. 根据开发规范与流程和设计文档完成系统编码，修改，单元测试，部署，实施等任务；
3. 积极配合项目整合测试，负责相关项目后续维护和产品升级。""",
    "url": "https://www.shixiseng.com/job/job_001"
}

# 读取真实简历文件
def load_real_resume() -> str:
    """从 storage/original/demo_user/ 目录读取真实简历"""
    resume_path = Path("e:/_AI项目研究/AutoResume/backend/storage/original/demo_user/曾皓-简历.docx")
    
    if not resume_path.exists():
        raise FileNotFoundError(f"简历文件不存在: {resume_path}")
    
    print(f"📄 读取真实简历: {resume_path.name}")
    
    try:
        from docx import Document
        doc = Document(str(resume_path))
        content = '\n'.join([para.text for para in doc.paragraphs])
        print(f"✅ 简历读取成功，长度: {len(content)} 字符")
        return content
    except Exception as e:
        print(f"❌ 读取简历失败: {e}")
        raise

# 加载真实简历
SAMPLE_RESUME = load_real_resume()


# ==================== 测试类 ====================

class TestOrchestratorWorkflow:
    """测试Orchestrator完整执行流程"""
    
    @pytest.fixture
    def test_task_id(self):
        """生成测试任务ID"""
        return f"test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    @pytest.fixture
    def initial_state(self, test_task_id) -> AgentState:
        """创建测试初始状态"""
        return create_initial_state(
            task_id=test_task_id,
            resume_raw=SAMPLE_RESUME,
            jd_list=[REAL_JD_DATA]
        )
    
    @pytest.mark.asyncio
    async def test_initialize_node(self, initial_state):
        """测试初始化节点"""
        print("\n" + "="*60)
        print("🧪 TEST: Initialize Node")
        print("="*60)
        
        result = initialize_node(initial_state)
        
        assert result["current_state"] == TaskState.INIT
        assert "messages" in result
        print(f"✅ Initialize node passed. State: {result['current_state'].value}")
    
    @pytest.mark.asyncio
    async def test_jd_analyzer_node(self, initial_state):
        """测试JD分析节点"""
        print("\n" + "="*60)
        print("🧪 TEST: JD Analyzer Node")
        print("="*60)
        
        # 先设置target_jd
        initial_state["target_jd"] = REAL_JD_DATA
        
        result = await jd_analyzer_node(initial_state)
        
        assert result["current_state"] == TaskState.ANALYZED
        assert "suggestions" in result
        assert "target_jd" in result
        assert result["target_jd"]["title"] == "Java后端开发工程师"
        
        print(f"✅ JD Analyzer node passed.")
        print(f"   - Generated {len(result['suggestions'])} suggestions")
        print(f"   - Target JD: {result['target_jd']['title']}")
        print(f"   - Missing skills: {result.get('missing_skills', [])}")
    
    @pytest.mark.asyncio
    async def test_resume_optimizer_node(self, initial_state):
        """测试简历优化节点"""
        print("\n" + "="*60)
        print("🧪 TEST: Resume Optimizer Node")
        print("="*60)
        
        # 准备前置状态
        initial_state["target_jd"] = REAL_JD_DATA
        initial_state["suggestions"] = [
            {"category": "技能", "content": "补充Spring Cloud和微服务经验", "priority": "high"},
            {"category": "项目", "content": "添加量化指标描述项目成果", "priority": "medium"},
        ]
        initial_state["retry_count"] = 0
        
        result = await resume_optimizer_node(initial_state)
        
        assert result["current_state"] == TaskState.OPTIMIZED
        assert "resume_optimized" in result
        assert "snapshot_path" in result
        assert len(result["resume_optimized"]) > len(initial_state["resume_raw"])
        
        print(f"✅ Resume Optimizer node passed.")
        print(f"   - Optimized resume length: {len(result['resume_optimized'])} chars")
        print(f"   - Snapshot saved: {result['snapshot_path']}")
    
    @pytest.mark.asyncio
    async def test_resume_reviewer_node(self, initial_state):
        """测试简历审核节点"""
        print("\n" + "="*60)
        print("🧪 TEST: Resume Reviewer Node")
        print("="*60)
        
        # 准备前置状态
        initial_state["resume_optimized"] = SAMPLE_RESUME + "\n\n## 优化补充\n- 精通Spring Cloud微服务架构\n- 熟练使用Redis、Kafka消息队列\n- 项目性能提升50%"
        initial_state["retry_count"] = 0
        
        result = await resume_reviewer_node(initial_state)
        
        assert result["current_state"] == TaskState.REVIEWING
        assert "review_result" in result
        assert "review_score" in result
        assert "snapshot_path" in result
        
        print(f"✅ Resume Reviewer node passed.")
        print(f"   - Review result: {result['review_result']}")
        print(f"   - Review score: {result['review_score']}")
        print(f"   - Final PDF: {result.get('final_pdf_path', 'N/A')}")
    
    @pytest.mark.asyncio
    async def test_job_submitter_node(self, initial_state):
        """测试岗位匹配节点"""
        print("\n" + "="*60)
        print("🧪 TEST: Job Submitter Node")
        print("="*60)
        
        # 准备前置状态
        initial_state["resume_optimized"] = SAMPLE_RESUME
        
        result = await job_submitter_node(initial_state)
        
        assert result["current_state"] == TaskState.MATCH_FINISHED
        assert "match_results" in result
        assert result["is_finished"] is True
        
        print(f"✅ Job Submitter node passed.")
        print(f"   - Generated {len(result['match_results'])} match results")
        if result["match_results"]:
            top_match = result["match_results"][0]
            print(f"   - Top match score: {top_match['score']}")
    
    @pytest.mark.asyncio
    async def test_full_workflow(self, test_task_id):
        """测试完整工作流"""
        print("\n" + "="*60)
        print("🧪 TEST: Full Workflow Integration")
        print(f"Task ID: {test_task_id}")
        print("="*60)
        
        # 准备初始状态
        initial_state = create_initial_state(
            task_id=test_task_id,
            resume_raw=SAMPLE_RESUME,
            jd_list=[REAL_JD_DATA]
        )
        initial_state["target_jd"] = REAL_JD_DATA
        
        print(f"\n📋 Initial State:")
        print(f"   - Task ID: {initial_state['task_id']}")
        print(f"   - Resume length: {len(initial_state['resume_raw'])} chars")
        print(f"   - JD count: {len(initial_state['jd_list'])}")
        
        # 执行完整工作流
        print(f"\n🚀 Starting workflow execution...")
        start_time = datetime.now()
        
        # 配置LangGraph所需的参数
        config = {
            "configurable": {
                "thread_id": test_task_id,
                "checkpoint_ns": "test",
                "checkpoint_id": "1"
            }
        }
        
        try:
            result = await resume_optimization_app.ainvoke(initial_state, config=config)
            
            duration = (datetime.now() - start_time).total_seconds()
            
            print(f"\n✅ Workflow completed in {duration:.2f}s")
            print(f"\n📊 Final Results:")
            print(f"   - Final state: {result.get('current_state', 'Unknown')}")
            print(f"   - Review result: {result.get('review_result', 'N/A')}")
            print(f"   - Review score: {result.get('review_score', 'N/A')}")
            print(f"   - Snapshot path: {result.get('snapshot_path', 'N/A')}")
            print(f"   - Final PDF: {result.get('final_pdf_path', 'N/A')}")
            
            # 验证结果
            assert result["current_state"] in [TaskState.REVIEWING, TaskState.MATCH_FINISHED]
            assert "resume_optimized" in result
            assert len(result["resume_optimized"]) > 0
            
            # 打印优化后的简历前500字符
            print(f"\n📝 Optimized Resume Preview:")
            print("-" * 60)
            print(result["resume_optimized"][:500])
            print("-" * 60)
            
        except Exception as e:
            print(f"\n❌ Workflow failed: {e}")
            import traceback
            traceback.print_exc()
            raise


class TestWithRealResume:
    """使用真实简历文件测试"""
    
    @pytest.mark.asyncio
    async def test_workflow_with_real_resume(self):
        """使用真实简历文件测试完整流程"""
        print("\n" + "="*60)
        print("🧪 TEST: Full Workflow with Real Resume")
        print("="*60)
        
        # 尝试读取真实简历
        from utils.file_storage import get_storage_manager
        
        storage = get_storage_manager()
        user_dir = storage.original_dir / "demo_user"
        
        if not user_dir.exists():
            pytest.skip("Real resume not found, skipping test")
        
        # 查找简历文件
        resume_files = [f for f in user_dir.iterdir() 
                       if f.suffix.lower() in ['.docx', '.doc', '.pdf', '.txt']
                       and f.name != 'README.md']
        
        if not resume_files:
            pytest.skip("No resume files found, skipping test")
        
        # 读取简历内容
        latest_resume = resume_files[0]
        print(f"📄 Loading real resume: {latest_resume.name}")
        
        ext = latest_resume.suffix.lower()
        resume_content = ""
        
        if ext in ['.docx', '.doc']:
            try:
                from docx import Document
                doc = Document(str(latest_resume))
                resume_content = '\n'.join([para.text for para in doc.paragraphs])
            except Exception as e:
                pytest.skip(f"Failed to read docx: {e}")
        elif ext == '.pdf':
            try:
                import PyPDF2
                text = []
                with open(str(latest_resume), 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    for page in reader.pages:
                        text.append(page.extract_text())
                resume_content = '\n'.join(text)
            except Exception as e:
                pytest.skip(f"Failed to read pdf: {e}")
        
        print(f"✅ Resume loaded, length: {len(resume_content)} chars")
        
        # 创建任务ID
        task_id = f"real_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # 准备初始状态
        initial_state = create_initial_state(
            task_id=task_id,
            resume_raw=resume_content,
            jd_list=[REAL_JD_DATA]
        )
        initial_state["target_jd"] = REAL_JD_DATA
        
        # 执行工作流
        print(f"\n🚀 Starting workflow with real resume...")
        start_time = datetime.now()
        
        try:
            result = await resume_optimization_app.ainvoke(initial_state)
            
            duration = (datetime.now() - start_time).total_seconds()
            
            print(f"\n✅ Workflow completed in {duration:.2f}s")
            print(f"\n📊 Results:")
            print(f"   - Review score: {result.get('review_score', 'N/A')}")
            print(f"   - Final PDF: {result.get('final_pdf_path', 'N/A')}")
            
            assert result.get("review_score", 0) > 0
            assert result.get("final_pdf_path") is not None
            
        except Exception as e:
            print(f"\n❌ Workflow failed: {e}")
            raise


# ==================== 直接运行测试 ====================

if __name__ == "__main__":
    print("\n" + "="*70)
    print("🚀 Orchestrator Workflow Test Suite")
    print("="*70)
    
    # 运行测试
    pytest.main([
        __file__,
        "-v",
        "-s",
        "--tb=short",
        "-k", "test_full_workflow or test_workflow_with_real_resume"
    ])
