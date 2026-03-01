"""
问答路由模块
处理聊天问答相关接口
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional

from backend.services.db import db_service
from backend.services.rag import rag_service

# 创建路由
router = APIRouter(prefix="/api", tags=["chat"])


class ChatRequest(BaseModel):
    """问答请求模型"""
    doc_id: Optional[int] = None
    kb_id: Optional[int] = None  # 知识库ID
    question: str
    model: Optional[str] = None


class ChatResponse(BaseModel):
    """问答响应模型"""
    conv_id: int
    message: str


@router.post("/chat", response_model=ChatResponse)
async def create_chat(request: ChatRequest):
    """
    创建问答对话（非流式）

    Args:
        request: 问答请求（支持 doc_id 或 kb_id）

    Returns:
        问答结果
    """
    # 验证参数
    if not request.doc_id and not request.kb_id:
        raise HTTPException(status_code=400, detail="请提供 doc_id 或 kb_id")

    context_chunks = []

    if request.kb_id:
        # 按知识库搜索
        kb = db_service.get_knowledge_base(request.kb_id)
        if not kb:
            raise HTTPException(status_code=404, detail="知识库不存在")

        # 检查知识库是否有文档
        documents = db_service.get_all_documents(request.kb_id)
        if not documents:
            raise HTTPException(status_code=400, detail="知识库中没有文档")

        try:
            context_chunks = rag_service.search_by_kb(request.kb_id, request.question)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"检索失败: {str(e)}")
    else:
        # 按文档搜索
        documents = db_service.get_all_documents()
        doc_ids = [doc.id for doc in documents]

        if request.doc_id not in doc_ids:
            raise HTTPException(status_code=404, detail="文档不存在")

        try:
            context_chunks = rag_service.search(request.doc_id, request.question, kb_id=None)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"检索失败: {str(e)}")

    if not context_chunks:
        raise HTTPException(status_code=400, detail="未找到相关文档内容")

    # 创建对话记录
    conv_id = db_service.add_conversation(
        document_id=request.doc_id,
        question=request.question,
        answer=""  # 初始为空，等待流式完成后更新
    )

    # 生成回答
    full_answer = ""
    for chunk in rag_service.stream_chat(
        request.doc_id or 0,
        request.question,
        context_chunks,
        model=request.model,
        kb_id=request.kb_id
    ):
        full_answer += chunk

    # 更新对话记录的回答
    db_service.update_conversation(conv_id, full_answer)

    return ChatResponse(conv_id=conv_id, message=full_answer)


@router.post("/chat/stream")
async def stream_chat(request: ChatRequest):
    """
    流式问答接口

    使用 Server-Sent Events (SSE) 实现流式响应

    Args:
        request: 问答请求（支持 doc_id 或 kb_id）

    Returns:
        流式响应
    """
    # 验证参数
    if not request.doc_id and not request.kb_id:
        raise HTTPException(status_code=400, detail="请提供 doc_id 或 kb_id")

    context_chunks = []

    if request.kb_id:
        # 按知识库搜索
        kb = db_service.get_knowledge_base(request.kb_id)
        if not kb:
            raise HTTPException(status_code=404, detail="知识库不存在")

        # 检查知识库是否有文档
        documents = db_service.get_all_documents(request.kb_id)
        if not documents:
            raise HTTPException(status_code=400, detail="知识库中没有文档")

        try:
            context_chunks = rag_service.search_by_kb(request.kb_id, request.question)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"检索失败: {str(e)}")
    else:
        # 按文档搜索
        documents = db_service.get_all_documents()
        doc_ids = [doc.id for doc in documents]

        if request.doc_id not in doc_ids:
            raise HTTPException(status_code=404, detail="文档不存在")

        try:
            context_chunks = rag_service.search(request.doc_id, request.question)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"检索失败: {str(e)}")

    if not context_chunks:
        raise HTTPException(status_code=400, detail="未找到相关文档内容")

    # 创建对话记录
    conv_id = db_service.add_conversation(
        document_id=request.doc_id,
        question=request.question,
        answer=""
    )

    async def generate_response():
        """生成流式响应"""
        full_answer = ""

        try:
            # 流式生成回答
            for chunk in rag_service.stream_chat(
                request.doc_id or 0,
                request.question,
                context_chunks,
                model=request.model,
                kb_id=request.kb_id
            ):
                full_answer += chunk
                # 发送数据块
                yield f"data: {chunk}\n\n"

            # 更新对话记录的回答
            db_service.update_conversation(conv_id, full_answer)

            # 发送完成信号
            yield f"data: [DONE]\n\n"

        except Exception as e:
            # 发送错误信息
            yield f"data: [ERROR] {str(e)}\n\n"

    return StreamingResponse(
        generate_response(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )