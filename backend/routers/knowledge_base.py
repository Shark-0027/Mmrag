"""
知识库管理路由模块
处理知识库相关接口
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from backend.services.db import db_service

# 创建路由
router = APIRouter(prefix="/api/knowledge-bases", tags=["knowledge-bases"])


class KnowledgeBaseCreate(BaseModel):
    """创建知识库请求模型"""
    name: str
    description: Optional[str] = None
    type: str = 'independent'


class KnowledgeBaseUpdate(BaseModel):
    """更新知识库请求模型"""
    name: Optional[str] = None
    description: Optional[str] = None
    type: Optional[str] = None


class KnowledgeBaseResponse(BaseModel):
    """知识库响应模型"""
    id: int
    name: str
    description: Optional[str]
    type: str
    created_at: str


class KBSettingsCreate(BaseModel):
    """知识库配置请求模型"""
    chat_model: Optional[str] = None
    embedding_model: Optional[str] = None
    system_prompt: Optional[str] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None


class KBSettingsResponse(BaseModel):
    """知识库配置响应模型"""
    knowledge_base_id: int
    chat_model: str
    embedding_model: str
    system_prompt: str
    temperature: float
    top_p: float


@router.get("", response_model=list[KnowledgeBaseResponse])
async def get_knowledge_bases():
    """
    获取知识库列表
    """
    kbs = db_service.get_all_knowledge_bases()
    return [
        KnowledgeBaseResponse(
            id=kb.id,
            name=kb.name,
            description=kb.description,
            type=kb.type,
            created_at=kb.created_at.isoformat() if kb.created_at else ""
        )
        for kb in kbs
    ]


@router.post("", response_model=KnowledgeBaseResponse)
async def create_knowledge_base(request: KnowledgeBaseCreate):
    """
    创建知识库
    """
    kb_id = db_service.create_knowledge_base(
        name=request.name,
        description=request.description,
        kb_type=request.type
    )
    kb = db_service.get_knowledge_base(kb_id)
    if not kb:
        raise HTTPException(status_code=500, detail="创建知识库失败")

    return KnowledgeBaseResponse(
        id=kb.id,
        name=kb.name,
        description=kb.description,
        type=kb.type,
        created_at=kb.created_at.isoformat() if kb.created_at else ""
    )


@router.put("/{kb_id}", response_model=KnowledgeBaseResponse)
async def update_knowledge_base(kb_id: int, request: KnowledgeBaseUpdate):
    """
    更新知识库
    """
    kb = db_service.get_knowledge_base(kb_id)
    if not kb:
        raise HTTPException(status_code=404, detail="知识库不存在")

    db_service.update_knowledge_base(
        kb_id=kb_id,
        name=request.name,
        description=request.description,
        kb_type=request.type
    )

    kb = db_service.get_knowledge_base(kb_id)
    return KnowledgeBaseResponse(
        id=kb.id,
        name=kb.name,
        description=kb.description,
        type=kb.type,
        created_at=kb.created_at.isoformat() if kb.created_at else ""
    )


@router.delete("/{kb_id}")
async def delete_knowledge_base(kb_id: int):
    """
    删除知识库
    """
    kb = db_service.get_knowledge_base(kb_id)
    if not kb:
        raise HTTPException(status_code=404, detail="知识库不存在")

    db_service.delete_knowledge_base(kb_id)
    return {"message": "知识库删除成功"}


@router.get("/{kb_id}/settings", response_model=KBSettingsResponse)
async def get_kb_settings(kb_id: int):
    """
    获取知识库配置
    """
    kb = db_service.get_knowledge_base(kb_id)
    if not kb:
        raise HTTPException(status_code=404, detail="知识库不存在")

    settings = db_service.get_knowledge_base_settings(kb_id)
    if not settings:
        raise HTTPException(status_code=404, detail="知识库配置不存在")

    return KBSettingsResponse(
        knowledge_base_id=kb_id,
        chat_model=settings.chat_model,
        embedding_model=settings.embedding_model,
        system_prompt=settings.system_prompt,
        temperature=settings.temperature,
        top_p=settings.top_p
    )


@router.put("/{kb_id}/settings", response_model=KBSettingsResponse)
async def update_kb_settings(kb_id: int, request: KBSettingsCreate):
    """
    更新知识库配置
    """
    kb = db_service.get_knowledge_base(kb_id)
    if not kb:
        raise HTTPException(status_code=404, detail="知识库不存在")

    db_service.update_knowledge_base_settings(
        kb_id=kb_id,
        chat_model=request.chat_model,
        embedding_model=request.embedding_model,
        system_prompt=request.system_prompt,
        temperature=request.temperature,
        top_p=request.top_p
    )

    settings = db_service.get_knowledge_base_settings(kb_id)
    return KBSettingsResponse(
        knowledge_base_id=kb_id,
        chat_model=settings.chat_model,
        embedding_model=settings.embedding_model,
        system_prompt=settings.system_prompt,
        temperature=settings.temperature,
        top_p=settings.top_p
    )