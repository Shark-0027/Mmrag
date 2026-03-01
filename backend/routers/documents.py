"""
文档管理路由模块
处理文档相关接口
"""
import os
import tempfile
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from typing import Optional

from backend.services.db import db_service
from backend.services.rag import rag_service

# 创建路由
router = APIRouter(prefix="/api/documents", tags=["documents"])

# 临时文件目录
TEMP_DIR = tempfile.gettempdir()


class DocumentResponse(BaseModel):
    """文档响应模型"""
    id: int
    filename: str
    knowledge_base_id: Optional[int]
    file_path: Optional[str]
    created_at: str


class UploadResponse(BaseModel):
    """上传响应模型"""
    doc_id: int
    filename: str
    chunks: int
    message: str


class RebuildResponse(BaseModel):
    """重建索引响应模型"""
    doc_id: int
    chunks: int
    message: str


@router.get("", response_model=list[DocumentResponse])
async def get_documents(kb_id: Optional[int] = None):
    """
    获取文档列表，可按知识库筛选

    Args:
        kb_id: 知识库ID（可选）
    """
    documents = db_service.get_all_documents(kb_id)
    return [
        DocumentResponse(
            id=doc.id,
            filename=doc.filename,
            knowledge_base_id=doc.knowledge_base_id,
            file_path=doc.file_path,
            created_at=doc.created_at.isoformat() if doc.created_at else ""
        )
        for doc in documents
    ]


@router.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...), kb_id: Optional[int] = None):
    """
    上传文档接口

    支持 PDF、TXT、DOCX 和 MD 格式的文件上传，
    自动进行文本提取、切分和向量存储

    Args:
        file: 上传的文件
        kb_id: 知识库ID（可选）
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

        # 添加文档记录到数据库（包含知识库ID和文件路径）
        doc_id = db_service.add_document(
            filename=file.filename,
            knowledge_base_id=kb_id,
            file_path=file_path
        )

        # 处理文档（切分、Embedding、存储）
        try:
            chunks = rag_service.add_documents(doc_id, file.filename, file_path, kb_id)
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


@router.delete("/{doc_id}")
async def delete_document(doc_id: int):
    """
    删除文档（含向量数据）

    Args:
        doc_id: 文档ID
    """
    doc = db_service.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    # 获取知识库ID
    kb_id = doc.knowledge_base_id

    # 删除向量数据
    rag_service.delete_document(doc_id, kb_id)

    # 删除数据库记录
    db_service.delete_document(doc_id)

    return {"message": "文档删除成功"}


@router.post("/{doc_id}/rebuild", response_model=RebuildResponse)
async def rebuild_document_index(doc_id: int):
    """
    重建文档索引

    Args:
        doc_id: 文档ID
    """
    doc = db_service.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    # 检查文件路径是否存在
    file_path = doc.file_path
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="原始文件不存在，无法重建索引")

    # 获取知识库ID
    kb_id = doc.knowledge_base_id

    # 重建索引
    try:
        chunks = rag_service.rebuild_index(doc_id, doc.filename, file_path, kb_id)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"索引重建失败: {str(e)}"
        )

    return RebuildResponse(
        doc_id=doc_id,
        chunks=chunks,
        message="索引重建成功"
    )