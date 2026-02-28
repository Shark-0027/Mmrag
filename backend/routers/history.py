"""
历史记录路由模块
处理历史记录查询和文档管理接口
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from backend.services.db import db_service
from backend.services.rag import rag_service

# 创建路由
router = APIRouter(prefix="/api", tags=["history"])


class DocumentResponse(BaseModel):
    """文档响应模型"""
    id: int
    filename: str
    created_at: str


class ConversationResponse(BaseModel):
    """对话响应模型"""
    id: int
    document_id: Optional[int]
    question: str
    answer: Optional[str]
    created_at: str
    document_filename: Optional[str] = None


@router.get("/documents", response_model=List[DocumentResponse])
async def get_documents():
    """
    获取文档列表

    Returns:
        所有已上传的文档列表
    """
    documents = db_service.get_all_documents()

    return [
        DocumentResponse(
            id=doc.id,
            filename=doc.filename,
            created_at=doc.created_at.strftime("%Y-%m-%d %H:%M:%S")
        )
        for doc in documents
    ]


@router.delete("/documents/{doc_id}")
async def delete_document(doc_id: int):
    """
    删除文档

    同时删除数据库记录和向量存储中的数据

    Args:
        doc_id: 文档ID

    Returns:
        删除结果
    """
    # 验证文档是否存在
    documents = db_service.get_all_documents()
    doc_ids = [doc.id for doc in documents]

    if doc_id not in doc_ids:
        raise HTTPException(status_code=404, detail="文档不存在")

    # 删除向量数据
    try:
        rag_service.delete_document(doc_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除向量数据失败: {str(e)}")

    # 删除数据库记录
    try:
        db_service.delete_document(doc_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除数据库记录失败: {str(e)}")

    return {"message": "文档删除成功"}


@router.get("/history", response_model=List[ConversationResponse])
async def get_history():
    """
    获取对话历史列表

    Returns:
        所有对话历史记录
    """
    conversations = db_service.get_all_conversations()

    # 获取文档信息用于显示文件名
    documents = db_service.get_all_documents()
    doc_map = {doc.id: doc.filename for doc in documents}

    return [
        ConversationResponse(
            id=conv.id,
            document_id=conv.document_id,
            question=conv.question,
            answer=conv.answer,
            created_at=conv.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            document_filename=doc_map.get(conv.document_id) if conv.document_id else None
        )
        for conv in conversations
    ]


@router.get("/history/{conv_id}", response_model=ConversationResponse)
async def get_conversation(conv_id: int):
    """
    获取单条对话详情

    Args:
        conv_id: 对话ID

    Returns:
        对话详情
    """
    conv = db_service.get_conversation(conv_id)

    if not conv:
        raise HTTPException(status_code=404, detail="对话记录不存在")

    # 获取文档文件名
    document_filename = None
    if conv.document_id:
        documents = db_service.get_all_documents()
        doc_map = {doc.id: doc.filename for doc in documents}
        document_filename = doc_map.get(conv.document_id)

    return ConversationResponse(
        id=conv.id,
        document_id=conv.document_id,
        question=conv.question,
        answer=conv.answer,
        created_at=conv.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        document_filename=document_filename
    )