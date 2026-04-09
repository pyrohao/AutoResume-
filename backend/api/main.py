"""
FastAPI 主应用
提供REST API和WebSocket接口
"""

from fastapi import FastAPI, WebSocket, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import uuid

from backend.api.websocket import handle_websocket
from backend.api.router_agent import router_agent
from backend.api.resume_routes import router as resume_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    print("🚀 AutoResume API 服务启动")
    yield
    # 关闭时执行
    print("👋 AutoResume API 服务关闭")


# 创建FastAPI应用
app = FastAPI(
    title="AutoResume API",
    description="智能简历优化系统 API",
    version="1.0.0",
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册简历管理路由
app.include_router(resume_router, prefix="/api")


# ==================== REST API ====================

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "AutoResume API 服务运行中",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/api/v1/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "AutoResume API",
        "version": "1.0.0"
    }


@app.post("/api/v1/sessions")
async def create_session():
    """
    创建新会话
    
    Returns:
        session_id: 会话ID
    """
    session = router_agent.create_session()
    return {
        "success": True,
        "session_id": session.session_id,
        "stage": session.stage.value
    }


@app.get("/api/v1/sessions/{session_id}")
async def get_session(session_id: str):
    """
    获取会话状态
    
    Args:
        session_id: 会话ID
    """
    state = router_agent.get_session_state(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="会话不存在")
    return {
        "success": True,
        "data": state
    }


@app.post("/api/v1/sessions/{session_id}/message")
async def send_message(session_id: str, message: dict):
    """
    发送消息（REST方式，非WebSocket）
    
    Args:
        session_id: 会话ID
        message: { "content": "消息内容" }
    """
    content = message.get("content", "")
    if not content:
        raise HTTPException(status_code=400, detail="消息内容不能为空")
    
    response = await router_agent.process_message(session_id, content)
    return {
        "success": True,
        "data": response
    }


@app.post("/api/v1/sessions/{session_id}/select-job")
async def select_job(session_id: str, job_data: dict):
    """
    选择目标岗位
    
    Args:
        session_id: 会话ID
        job_data: { "job_id": "岗位ID" }
    """
    job_id = job_data.get("job_id")
    if not job_id:
        raise HTTPException(status_code=400, detail="job_id不能为空")
    
    response = await router_agent.process_message(
        session_id, f"SELECT_JOB:{job_id}"
    )
    return {
        "success": True,
        "data": response
    }


@app.post("/api/v1/sessions/{session_id}/upload-resume")
async def upload_resume_text(session_id: str, resume_data: dict):
    """
    上传简历文本内容
    
    Args:
        session_id: 会话ID
        resume_data: { "content": "简历内容" }
    """
    content = resume_data.get("content", "")
    if not content:
        raise HTTPException(status_code=400, detail="简历内容不能为空")
    
    response = await router_agent.process_message(session_id, content)
    return {
        "success": True,
        "data": response
    }


@app.post("/api/v1/sessions/{session_id}/upload-resume-file")
async def upload_resume_file(session_id: str, file: UploadFile = File(...)):
    """
    上传简历文件（PDF/DOCX/TXT）
    
    Args:
        session_id: 会话ID
        file: 简历文件
    """
    # 读取文件内容
    content = await file.read()
    
    # 根据文件类型解析（简化处理，实际应使用LlamaIndex）
    try:
        text_content = content.decode('utf-8')
    except:
        text_content = content.decode('utf-8', errors='ignore')
    
    if not text_content:
        raise HTTPException(status_code=400, detail="无法读取文件内容")
    
    response = await router_agent.process_message(session_id, text_content)
    return {
        "success": True,
        "data": response
    }


@app.post("/api/v1/jobs/search")
async def search_jobs(search_params: dict):
    """
    直接搜索岗位（无需会话）
    
    Args:
        search_params: {
            "keyword": "关键词",
            "city": "城市",
            "max_items": 10
        }
    """
    from backend.api.tools import get_tool
    
    keyword = search_params.get("keyword", "")
    city = search_params.get("city", "")
    max_items = search_params.get("max_items", 10)
    
    if not keyword or not city:
        raise HTTPException(status_code=400, detail="keyword和city不能为空")
    
    tool = get_tool("job_search")
    if not tool:
        raise HTTPException(status_code=500, detail="搜索工具不可用")
    
    try:
        result = await tool.ainvoke({
            "keyword": keyword,
            "city": city,
            "max_items": max_items
        })
        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@app.get("/api/v1/jobs/{job_id}")
async def get_job_detail(job_id: str):
    """
    获取岗位详情
    
    Args:
        job_id: 岗位ID或URL
    """
    from backend.api.tools import get_tool
    
    tool = get_tool("job_detail")
    if not tool:
        raise HTTPException(status_code=500, detail="详情工具不可用")
    
    try:
        result = await tool.ainvoke({"job_url": job_id})
        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取详情失败: {str(e)}")


# ==================== WebSocket ====================

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """
    WebSocket 实时通信接口
    
    连接后自动创建会话并开始对话流程
    
    消息格式:
    {
        "type": "message|select_job|upload_resume|get_status",
        "content": "消息内容",
        "data": {}
    }
    """
    await handle_websocket(websocket, session_id)


# ==================== 错误处理 ====================

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理"""
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": str(exc),
            "message": "服务器内部错误"
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
