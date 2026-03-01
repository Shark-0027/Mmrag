"""
上传路由模块
处理文档上传相关接口
"""
import os
import tempfile
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel

from backend.services.db import db_service
from backend.services.rag import rag_service

# 创建路由
router = APIRouter(prefix="/api", tags=["upload"])

# 临时文件目录
TEMP_DIR = tempfile.gettempdir()


class UploadResponse(BaseModel):
    """上传响应模型"""
    doc_id: int
    filename: str
    chunks: int
    message: str


@router.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """
    上传文档接口

    支持 PDF、TXT、DOCX 和 MD 格式的文件上传，
    自动进行文本提取、切分和向量存储

    Args:
        file: 上传的文件

    Returns:
        上传结果信息
    """
    # 验证文件类型
    allowed_extensions = {'.pdf', '.txt', '.docx', '.md'}
    ext = os.path.splitext(file.filename)[1].lower()

    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型: {ext}，仅支持 PDF、TXT、DOCX 和 MD"
        )

    # 保存上传的文件到临时目录
    file_path = os.path.join(TEMP_DIR, file.filename)

    try:
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        # 添加文档记录到数据库
        doc_id = db_service.add_document(filename=file.filename)

        # 处理文档（切分、Embedding、存储）
        try:
            chunks = rag_service.add_documents(doc_id, file.filename, file_path)
        except Exception as e:
            # 文档处理失败，删除数据库记录
            db_service.delete_document(doc_id)
            raise HTTPException(
                status_code=500,
                detail=f"文档处理失败: {str(e)}"
            )

        return UploadResponse(
            doc_id=doc_id,
            filename=file.filename,
            chunks=chunks,
            message="文档上传成功"
        )

    finally:
        # 清理临时文件
        if os.path.exists(file_path):
            os.remove(file_path)