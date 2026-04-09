"""
简历文件存储管理模块
支持：
1. 用户基础简历上传（doc/pdf）
2. 简历优化中间快照保存（txt/md）
3. 优化后PDF简历生成
"""
import os
import shutil
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid

# 尝试导入PDF处理库
try:
    from docx import Document as DocxDocument
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

try:
    import PyPDF2
    HAS_PDF = True
except ImportError:
    HAS_PDF = False

# 导入中文PDF生成器
try:
    from backend.utils.pdf_generator import generate_resume_pdf, HAS_REPORTLAB
except ImportError:
    HAS_REPORTLAB = False


class ResumeStorageManager:
    """简历存储管理器"""
    
    def __init__(self, base_dir: str = None):
        """
        初始化存储管理器
        
        Args:
            base_dir: 存储根目录，默认使用相对于backend目录的storage
        """
        if base_dir is None:
            # 自动定位到backend目录下的storage
            backend_dir = Path(__file__).parent.parent
            base_dir = backend_dir / "storage"
        
        self.base_dir = Path(base_dir)
        self._init_directories()
    
    def _init_directories(self):
        """初始化存储目录结构"""
        # 用户基础简历目录（原始上传的doc/pdf）
        self.original_dir = self.base_dir / "original"
        # 优化中间快照目录（txt/md格式）
        self.snapshots_dir = self.base_dir / "snapshots"
        # 最终优化PDF目录
        self.final_dir = self.base_dir / "final"
        
        # 创建目录
        for dir_path in [self.original_dir, self.snapshots_dir, self.final_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)
    
    def save_original_resume(self, user_id: str, file_content: bytes, 
                            filename: str, file_type: str) -> Dict[str, Any]:
        """
        保存用户上传的原始简历
        
        Args:
            user_id: 用户ID
            file_content: 文件二进制内容
            filename: 原始文件名
            file_type: 文件类型（doc/docx/pdf）
            
        Returns:
            保存结果信息
        """
        # 生成唯一文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = str(uuid.uuid4())[:8]
        ext = filename.split('.')[-1].lower()
        
        # 构建存储路径: storage/original/{user_id}/{timestamp}_{unique_id}.{ext}
        user_dir = self.original_dir / user_id
        user_dir.mkdir(parents=True, exist_ok=True)
        
        stored_filename = f"{timestamp}_{unique_id}.{ext}"
        file_path = user_dir / stored_filename
        
        # 保存文件
        with open(file_path, 'wb') as f:
            f.write(file_content)
        
        # 提取文本内容
        text_content = self._extract_text_from_file(str(file_path), ext)
        
        return {
            "success": True,
            "file_path": str(file_path),
            "filename": stored_filename,
            "original_name": filename,
            "file_type": ext,
            "text_content": text_content,
            "user_id": user_id,
            "created_at": timestamp
        }
    
    def _extract_text_from_file(self, file_path: str, file_type: str) -> str:
        """从文件中提取文本内容"""
        try:
            if file_type in ['docx', 'doc'] and HAS_DOCX:
                return self._extract_from_docx(file_path)
            elif file_type == 'pdf' and HAS_PDF:
                return self._extract_from_pdf(file_path)
            else:
                # 尝试作为文本读取
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    return f.read()
        except Exception as e:
            print(f"Error extracting text from {file_path}: {e}")
            return ""
    
    def _extract_from_docx(self, file_path: str) -> str:
        """从docx文件中提取文本"""
        if not HAS_DOCX:
            return ""
        try:
            doc = DocxDocument(file_path)
            text = []
            for para in doc.paragraphs:
                text.append(para.text)
            return '\n'.join(text)
        except Exception as e:
            print(f"Error reading docx: {e}")
            return ""
    
    def _extract_from_pdf(self, file_path: str) -> str:
        """从pdf文件中提取文本"""
        if not HAS_PDF:
            return ""
        try:
            text = []
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    text.append(page.extract_text())
            return '\n'.join(text)
        except Exception as e:
            print(f"Error reading pdf: {e}")
            return ""
    
    def save_snapshot(self, task_id: str, resume_content: str, 
                     stage: str, format: str = "md") -> Dict[str, Any]:
        """
        保存简历优化中间快照
        
        Args:
            task_id: 任务ID
            resume_content: 简历内容
            stage: 当前阶段（如：optimized_v1, reviewed_v2）
            format: 文件格式（txt/md）
            
        Returns:
            保存结果信息
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 构建存储路径: storage/snapshots/{task_id}/{stage}_{timestamp}.{format}
        task_dir = self.snapshots_dir / task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        
        filename = f"{stage}_{timestamp}.{format}"
        file_path = task_dir / filename
        
        # 保存文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(resume_content)
        
        return {
            "success": True,
            "file_path": str(file_path),
            "filename": filename,
            "stage": stage,
            "format": format,
            "task_id": task_id,
            "created_at": timestamp
        }
    
    def save_final_pdf(self, task_id: str, resume_content: str, 
                      metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """
        保存最终优化后的PDF简历
        
        Args:
            task_id: 任务ID
            resume_content: 简历内容（Markdown格式）
            metadata: 元数据（如：姓名、职位等）
            
        Returns:
            保存结果信息
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 构建存储路径: storage/final/{task_id}/resume_{timestamp}.pdf
        task_dir = self.final_dir / task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        
        filename = f"resume_{timestamp}.pdf"
        file_path = task_dir / filename
        
        # 生成PDF
        if HAS_REPORTLAB:
            self._generate_pdf(str(file_path), resume_content, metadata)
        else:
            # 如果没有reportlab，先保存为markdown
            md_filename = f"resume_{timestamp}.md"
            md_path = task_dir / md_filename
            with open(md_path, 'w', encoding='utf-8') as f:
                f.write(resume_content)
            filename = md_filename
            file_path = md_path
        
        return {
            "success": True,
            "file_path": str(file_path),
            "filename": filename,
            "task_id": task_id,
            "created_at": timestamp,
            "metadata": metadata or {}
        }
    
    def _generate_pdf(self, file_path: str, content: str,
                     metadata: Optional[Dict] = None):
        """生成PDF文件（使用中文PDF生成器）"""
        if not HAS_REPORTLAB:
            print("[Storage] ReportLab未安装，跳过PDF生成")
            return

        try:
            # 使用中文PDF生成器
            success = generate_resume_pdf(file_path, content, metadata)

            if not success:
                # 如果PDF生成失败，保存为Markdown
                print("[Storage] PDF生成失败，保存为Markdown格式")
                md_path = file_path.replace('.pdf', '.md')
                with open(md_path, 'w', encoding='utf-8') as f:
                    f.write(content)

        except Exception as e:
            print(f"[Storage] PDF生成异常: {e}")
            import traceback
            traceback.print_exc()

            # 如果PDF生成失败，保存为文本
            txt_path = file_path.replace('.pdf', '.txt')
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(content)
    
    def get_original_resume(self, user_id: str, filename: str) -> Optional[Dict[str, Any]]:
        """获取用户原始简历"""
        file_path = self.original_dir / user_id / filename
        if not file_path.exists():
            return None
        
        ext = filename.split('.')[-1].lower()
        text_content = self._extract_text_from_file(str(file_path), ext)
        
        return {
            "file_path": str(file_path),
            "filename": filename,
            "text_content": text_content
        }
    
    def get_latest_snapshot(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取最新的简历快照"""
        task_dir = self.snapshots_dir / task_id
        if not task_dir.exists():
            return None
        
        # 获取所有快照文件
        snapshots = sorted(task_dir.glob("*.*"), key=lambda x: x.stat().st_mtime, reverse=True)
        if not snapshots:
            return None
        
        latest = snapshots[0]
        with open(latest, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return {
            "file_path": str(latest),
            "filename": latest.name,
            "content": content
        }
    
    def get_final_resume(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取最终优化的简历"""
        task_dir = self.final_dir / task_id
        if not task_dir.exists():
            return None
        
        # 获取最新的PDF或MD文件
        files = sorted(task_dir.glob("resume_*"), key=lambda x: x.stat().st_mtime, reverse=True)
        if not files:
            return None
        
        latest = files[0]
        return {
            "file_path": str(latest),
            "filename": latest.name
        }
    
    def list_snapshots(self, task_id: str) -> List[Dict[str, Any]]:
        """列出所有快照"""
        task_dir = self.snapshots_dir / task_id
        if not task_dir.exists():
            return []
        
        snapshots = []
        for file_path in sorted(task_dir.glob("*.*")):
            snapshots.append({
                "filename": file_path.name,
                "file_path": str(file_path),
                "created_at": datetime.fromtimestamp(file_path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            })
        
        return snapshots


# 全局存储管理器实例
_storage_manager: Optional[ResumeStorageManager] = None


def get_storage_manager(base_dir: str = None) -> ResumeStorageManager:
    """获取存储管理器单例"""
    global _storage_manager
    if _storage_manager is None:
        _storage_manager = ResumeStorageManager(base_dir)
    return _storage_manager


def create_storage_manager(base_dir: str = None) -> ResumeStorageManager:
    """创建新的存储管理器实例"""
    return ResumeStorageManager(base_dir)
