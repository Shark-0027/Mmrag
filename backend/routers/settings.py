"""
设置管理模块
提供配置管理和环境变量更新功能
"""
import os
from typing import Optional
from fastapi import APIRouter
from pydantic import BaseModel
from dotenv import load_dotenv, set_key

router = APIRouter(prefix="/api/settings", tags=["settings"])

# 加载 .env 文件
load_dotenv()


class ModelSettings(BaseModel):
    """模型设置"""
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    chat_model: Optional[str] = None
    embedding_model: Optional[str] = None


class SettingsResponse(BaseModel):
    """设置响应"""
    base_url: str
    chat_model: str
    embedding_model: str
    has_api_key: bool


@router.get("", response_model=SettingsResponse)
async def get_settings():
    """
    获取当前设置
    """
    return SettingsResponse(
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        chat_model=os.getenv("CHAT_MODEL", "gpt-4o"),
        embedding_model=os.getenv("OPENAI_MODEL", "text-embedding-v3"),
        has_api_key=bool(os.getenv("OPENAI_API_KEY"))
    )


@router.post("")
async def update_settings(settings: ModelSettings):
    """
    更新设置
    """
    env_path = ".env"

    # 更新环境变量
    if settings.api_key is not None:
        set_key(env_path, "OPENAI_API_KEY", settings.api_key)
        os.environ["OPENAI_API_KEY"] = settings.api_key

    if settings.base_url is not None:
        set_key(env_path, "OPENAI_BASE_URL", settings.base_url)
        os.environ["OPENAI_BASE_URL"] = settings.base_url

    if settings.chat_model is not None:
        set_key(env_path, "CHAT_MODEL", settings.chat_model)
        os.environ["CHAT_MODEL"] = settings.chat_model

    if settings.embedding_model is not None:
        set_key(env_path, "OPENAI_MODEL", settings.embedding_model)
        os.environ["OPENAI_MODEL"] = settings.embedding_model

    # 重新加载环境变量
    load_dotenv(override=True)

    return {"message": "设置已更新", "status": "success"}