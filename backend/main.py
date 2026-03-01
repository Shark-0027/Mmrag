"""
RAG 知识库应用后端主入口
使用 FastAPI 框架提供 RESTful API
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routers import upload, chat, history, settings, knowledge_base, tags, documents
from backend.services.db import db_service

# 创建 FastAPI 应用
app = FastAPI(
    title="RAG 知识库 API",
    description="基于 LLM 的 RAG 知识库后端服务",
    version="1.0.0"
)

# 配置 CORS 跨域请求
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源
    allow_credentials=True,
    allow_methods=["*"],  # 允许所有方法
    allow_headers=["*"],  # 允许所有请求头
)


@app.get("/")
async def root():
    """根路径欢迎信息"""
    return {
        "message": "欢迎使用 RAG 知识库 API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "healthy"}


# 注册路由
app.include_router(upload.router)
app.include_router(chat.router)
app.include_router(history.router)
app.include_router(settings.router)
app.include_router(knowledge_base.router)
app.include_router(tags.router)
app.include_router(documents.router)


if __name__ == "__main__":
    import uvicorn

    # 启动服务
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )