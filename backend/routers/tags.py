"""
标签管理路由模块
处理标签相关接口
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from backend.services.db import db_service

# 创建路由
router = APIRouter(prefix="/api/tags", tags=["tags"])


class TagCreate(BaseModel):
    """创建标签请求模型"""
    name: str
    color: Optional[str] = '#3B82F6'


class TagResponse(BaseModel):
    """标签响应模型"""
    id: int
    name: str
    color: str


@router.get("", response_model=list[TagResponse])
async def get_tags():
    """
    获取标签列表
    """
    tags = db_service.get_all_tags()
    return [
        TagResponse(id=tag.id, name=tag.name, color=tag.color)
        for tag in tags
    ]


@router.post("", response_model=TagResponse)
async def create_tag(request: TagCreate):
    """
    创建标签
    """
    tag_id = db_service.create_tag(name=request.name, color=request.color)
    tags = db_service.get_all_tags()
    tag = next((t for t in tags if t.id == tag_id), None)
    if not tag:
        raise HTTPException(status_code=500, detail="创建标签失败")

    return TagResponse(id=tag.id, name=tag.name, color=tag.color)


@router.delete("/{tag_id}")
async def delete_tag(tag_id: int):
    """
    删除标签
    """
    tags = db_service.get_all_tags()
    tag = next((t for t in tags if t.id == tag_id), None)
    if not tag:
        raise HTTPException(status_code=404, detail="标签不存在")

    db_service.delete_tag(tag_id)
    return {"message": "标签删除成功"}


@router.post("/documents/{doc_id}/tags/{tag_id}")
async def add_tag_to_document(doc_id: int, tag_id: int):
    """
    为文档添加标签
    """
    doc = db_service.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    tags = db_service.get_all_tags()
    tag = next((t for t in tags if t.id == tag_id), None)
    if not tag:
        raise HTTPException(status_code=404, detail="标签不存在")

    db_service.add_tag_to_document(doc_id, tag_id)
    return {"message": "标签添加成功"}


@router.delete("/documents/{doc_id}/tags/{tag_id}")
async def remove_tag_from_document(doc_id: int, tag_id: int):
    """
    移除文档的标签
    """
    doc = db_service.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    db_service.remove_tag_from_document(doc_id, tag_id)
    return {"message": "标签移除成功"}


@router.get("/documents/{doc_id}", response_model=list[TagResponse])
async def get_document_tags(doc_id: int):
    """
    获取文档的所有标签
    """
    doc = db_service.get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    tags = db_service.get_document_tags(doc_id)
    return [
        TagResponse(id=tag.id, name=tag.name, color=tag.color)
        for tag in tags
    ]