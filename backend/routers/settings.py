"""
设置管理模块
提供配置管理和环境变量更新功能
"""
import os
from typing import Optional, List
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
    models: Optional[List[str]] = None
    system_prompt: Optional[str] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None


class SettingsResponse(BaseModel):
    """设置响应"""
    base_url: str
    chat_model: str
    embedding_model: str
    has_api_key: bool
    models: List[str] = []
    system_prompt: str = ""
    temperature: float = 0.7
    top_p: float = 0.9


@router.get("", response_model=SettingsResponse)
async def get_settings():
    """
    获取当前设置
    """
    # 解析模型列表（逗号分隔的字符串）
    models_str = os.getenv("MODELS", "")
    models = [m.strip() for m in models_str.split(",") if m.strip()] if models_str else [os.getenv("CHAT_MODEL", "gpt-4o")]

    return SettingsResponse(
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        chat_model=os.getenv("CHAT_MODEL", "gpt-4o"),
        embedding_model=os.getenv("OPENAI_MODEL", "text-embedding-v3"),
        has_api_key=bool(os.getenv("OPENAI_API_KEY")),
        models=models,
        system_prompt=os.getenv("SYSTEM_PROMPT", "你是一个有帮助的AI助手，请根据提供的上下文信息回答用户的问题。"),
        temperature=float(os.getenv("TEMPERATURE", "0.7")),
        top_p=float(os.getenv("TOP_P", "0.9"))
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

    if settings.models is not None:
        # 将模型列表转换为逗号分隔的字符串
        models_str = ",".join(settings.models)
        set_key(env_path, "MODELS", models_str)
        os.environ["MODELS"] = models_str

    if settings.system_prompt is not None:
        set_key(env_path, "SYSTEM_PROMPT", settings.system_prompt)
        os.environ["SYSTEM_PROMPT"] = settings.system_prompt

    if settings.temperature is not None:
        set_key(env_path, "TEMPERATURE", str(settings.temperature))
        os.environ["TEMPERATURE"] = str(settings.temperature)

    if settings.top_p is not None:
        set_key(env_path, "TOP_P", str(settings.top_p))
        os.environ["TOP_P"] = str(settings.top_p)

    # 重新加载环境变量
    load_dotenv(override=True)

    return {"message": "设置已更新", "status": "success"}