"""
简历文件管理API
提供简历上传、下载、查询等功能
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from fastapi.responses import FileResponse
from typing import Optional, List
import os

from backend.utils.file_storage import get_storage_manager


router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("/upload/{user_id}")
async def upload_resume(user_id: str, file: UploadFile = File(...)):
    """
    上传原始简历文件（支持doc/docx/pdf）
    
    Args:
        user_id: 用户ID
        file: 上传的文件
        
    Returns:
        上传结果，包含文件路径和提取的文本内容
    """
    # 检查文件类型
    filename = file.filename or ""
    ext = filename.split('.')[-1].lower()
    
    if ext not in ['doc', 'docx', 'pdf', 'txt']:
        raise HTTPException(
            status_code=400, 
            detail=f"不支持的文件类型: {ext}。请上传 doc, docx, pdf 或 txt 文件"
        )
    
    # 读取文件内容
    content = await file.read()
    
    # 保存文件
    storage = get_storage_manager()
    result = storage.save_original_resume(
        user_id=user_id,
        file_content=content,
        filename=filename,
        file_type=ext
    )
    
    if not result.get("success"):
        raise HTTPException(status_code=500, detail="文件保存失败")
    
    return {
        "success": True,
        "message": "文件上传成功",
        "data": {
            "filename": result["filename"],
            "original_name": result["original_name"],
            "file_type": result["file_type"],
            "text_content": result["text_content"][:500] + "..." if len(result["text_content"]) > 500 else result["text_content"],
            "created_at": result["created_at"]
        }
    }


@router.get("/original/{user_id}")
async def list_original_resumes(user_id: str):
    """
    列出用户的所有原始简历
    
    Args:
        user_id: 用户ID
        
    Returns:
        简历列表
    """
    storage = get_storage_manager()
    user_dir = storage.original_dir / user_id
    
    if not user_dir.exists():
        return {"success": True, "data": []}
    
    resumes = []
    for file_path in sorted(user_dir.glob("*.*"), key=lambda x: x.stat().st_mtime, reverse=True):
        resumes.append({
            "filename": file_path.name,
            "original_name": file_path.name,
            "file_type": file_path.suffix[1:],
            "created_at": os.path.getmtime(file_path)
        })
    
    return {"success": True, "data": resumes}


@router.get("/original/{user_id}/{filename}")
async def get_original_resume(user_id: str, filename: str):
    """
    获取原始简历文件
    
    Args:
        user_id: 用户ID
        filename: 文件名
        
    Returns:
        文件内容或下载
    """
    storage = get_storage_manager()
    result = storage.get_original_resume(user_id, filename)
    
    if not result:
        raise HTTPException(status_code=404, detail="文件不存在")
    
    file_path = result["file_path"]
    
    return FileResponse(
        file_path,
        filename=filename,
        media_type="application/octet-stream"
    )


@router.get("/original/{user_id}/{filename}/content")
async def get_original_resume_content(user_id: str, filename: str):
    """
    获取原始简历的文本内容
    
    Args:
        user_id: 用户ID
        filename: 文件名
        
    Returns:
        文本内容
    """
    storage = get_storage_manager()
    result = storage.get_original_resume(user_id, filename)
    
    if not result:
        raise HTTPException(status_code=404, detail="文件不存在")
    
    return {
        "success": True,
        "data": {
            "filename": filename,
            "text_content": result["text_content"]
        }
    }


@router.get("/snapshots/{task_id}")
async def list_snapshots(task_id: str):
    """
    列出任务的所有简历快照
    
    Args:
        task_id: 任务ID
        
    Returns:
        快照列表
    """
    storage = get_storage_manager()
    snapshots = storage.list_snapshots(task_id)
    
    return {"success": True, "data": snapshots}


@router.get("/snapshots/{task_id}/latest")
async def get_latest_snapshot(task_id: str):
    """
    获取最新的简历快照
    
    Args:
        task_id: 任务ID
        
    Returns:
        最新快照内容
    """
    storage = get_storage_manager()
    result = storage.get_latest_snapshot(task_id)
    
    if not result:
        raise HTTPException(status_code=404, detail="没有找到快照")
    
    return {
        "success": True,
        "data": {
            "filename": result["filename"],
            "content": result["content"]
        }
    }


@router.get("/final/{task_id}")
async def get_final_resume(task_id: str):
    """
    获取最终优化的简历
    
    Args:
        task_id: 任务ID
        
    Returns:
        最终简历文件
    """
    storage = get_storage_manager()
    result = storage.get_final_resume(task_id)
    
    if not result:
        raise HTTPException(status_code=404, detail="没有找到最终简历")
    
    file_path = result["file_path"]
    filename = result["filename"]
    
    return FileResponse(
        file_path,
        filename=filename,
        media_type="application/octet-stream"
    )


@router.get("/final/{task_id}/info")
async def get_final_resume_info(task_id: str):
    """
    获取最终简历的信息
    
    Args:
        task_id: 任务ID
        
    Returns:
        简历信息
    """
    storage = get_storage_manager()
    result = storage.get_final_resume(task_id)
    
    if not result:
        raise HTTPException(status_code=404, detail="没有找到最终简历")
    
    return {
        "success": True,
        "data": {
            "filename": result["filename"],
            "file_path": result["file_path"],
            "download_url": f"/api/resumes/final/{task_id}"
        }
    }
