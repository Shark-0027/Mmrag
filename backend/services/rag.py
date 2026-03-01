"""
RAG 服务模块
提供文档处理、Embedding、向量检索和问答功能
"""
import os
import tempfile
from typing import List, Dict, Any, Generator
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

import chromadb
from chromadb.config import Settings
from pypdf import PdfReader
from docx import Document
from openai import OpenAI

# 获取环境变量配置（不设置默认值，必须用户自己配置）
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL")
OPENAI_MODEL = os.getenv("OPENAI_MODEL")  # 必须用户配置
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL")  # Embedding 模型
CHAT_MODEL = os.getenv("CHAT_MODEL")  # 必须用户配置
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL")  # 必须用户配置
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma")
SYSTEM_PROMPT_DEFAULT = os.getenv("SYSTEM_PROMPT", "")
TEMPERATURE_DEFAULT = float(os.getenv("TEMPERATURE", "0.7"))
TOP_P_DEFAULT = float(os.getenv("TOP_P", "0.9"))


class RAGService:
    """RAG 服务类"""

    def __init__(self):
        """初始化 RAG 服务"""
        # 初始化 ChromaDB 客户端
        os.makedirs(CHROMA_PERSIST_DIR, exist_ok=True)
        self.chroma_client = chromadb.PersistentClient(
            path=CHROMA_PERSIST_DIR,
            settings=Settings(anonymized_telemetry=False)
        )

        # 初始化 OpenAI 客户端（如果配置了 API Key）
        self.openai_client = None
        if OPENAI_API_KEY:
            self.openai_client = OpenAI(
                api_key=OPENAI_API_KEY,
                base_url=OPENAI_BASE_URL
            )

    def _get_kb_settings(self, kb_id: int) -> Dict[str, Any]:
        """从数据库获取知识库配置"""
        from backend.services.db import db_service
        settings = db_service.get_knowledge_base_settings(kb_id)
        if settings:
            # 如果知识库配置了模型，直接返回
            if settings.chat_model or settings.embedding_model:
                return {
                    'chat_model': settings.chat_model,
                    'embedding_model': settings.embedding_model,
                    'system_prompt': settings.system_prompt,
                    'temperature': settings.temperature,
                    'top_p': settings.top_p
                }
        # 如果没有配置，返回空字典，让调用处报错
        return {}

    def _get_embedding_model(self, kb_id: int = None) -> str:
        """获取 embedding 模型 - 必须配置"""
        # 优先使用本地 embedding 模型（如果配置了 OLLAMA_MODEL 且没有云端 API Key）
        use_local_embedding = bool(OLLAMA_MODEL and not os.getenv("OPENAI_API_KEY"))
        if use_local_embedding and OLLAMA_MODEL:
            return OLLAMA_MODEL

        # 获取默认模型（用于回退）
        default_model = EMBEDDING_MODEL or OPENAI_MODEL or "text-embedding-v3"

        if kb_id:
            settings = self._get_kb_settings(kb_id)
            kb_model = settings.get('embedding_model') if settings else None
            # 如果知识库配置了模型且不是常见无效模型则使用
            if kb_model and kb_model not in ['qwen3-vl-embedding', 'qwen3-vl', '']:
                return kb_model
            # 无效配置，回退到默认

        # 使用默认模型
        if default_model and default_model != 'qwen3-vl-embedding':
            return default_model

        raise ValueError("未配置有效的 embedding 模型，请在 .env 文件中配置")

    def load_document(self, file_path: str) -> str:
        """
        加载文档内容

        Args:
            file_path: 文件路径

        Returns:
            文档文本内容
        """
        ext = os.path.splitext(file_path)[1].lower()

        if ext == '.pdf':
            return self._load_pdf(file_path)
        elif ext == '.txt':
            return self._load_txt(file_path)
        elif ext == '.docx':
            return self._load_docx(file_path)
        elif ext == '.md':
            return self._load_md(file_path)
        else:
            raise ValueError(f"不支持的文件类型: {ext}")

    def _load_pdf(self, file_path: str) -> str:
        """
        加载 PDF 文档

        Args:
            file_path: PDF 文件路径

        Returns:
            文档文本内容
        """
        text = ""
        reader = PdfReader(file_path)
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text

    def _load_txt(self, file_path: str) -> str:
        """
        加载 TXT 文档

        Args:
            file_path: TXT 文件路径

        Returns:
            文档文本内容
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()

    def _load_docx(self, file_path: str) -> str:
        """
        加载 DOCX 文档

        Args:
            file_path: DOCX 文件路径

        Returns:
            文档文本内容
        """
        doc = Document(file_path)
        text = []
        for paragraph in doc.paragraphs:
            text.append(paragraph.text)
        return '\n'.join(text)

    def _load_md(self, file_path: str) -> str:
        """
        加载 Markdown 文档

        Args:
            file_path: MD 文件路径

        Returns:
            文档文本内容
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()

    def split_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """
        将文本分割成小块

        Args:
            text: 原始文本
            chunk_size: 块大小（字符数）
            overlap: 块之间的重叠字符数

        Returns:
            文本块列表
        """
        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + chunk_size
            chunk = text[start:end]
            chunks.append(chunk)
            start = end - overlap

        return chunks

    def get_embeddings(self, texts: List[str], kb_id: int = None) -> List[List[float]]:
        """
        获取文本的 Embedding 向量

        Args:
            texts: 文本列表
            kb_id: 知识库ID（可选）

        Returns:
            Embedding 向量列表
        """
        embedding_model = self._get_embedding_model(kb_id)
        # 动态判断：优先使用云模型（如果配置了 API_KEY）
        use_local = bool(OLLAMA_MODEL and not os.getenv("OPENAI_API_KEY"))
        print(f"[DEBUG] get_embeddings called with kb_id={kb_id}, model={embedding_model}, use_local={use_local}")
        if use_local:
            return self._get_ollama_embeddings(texts, embedding_model)
        else:
            return self._get_openai_embeddings(texts, embedding_model)

    def _get_ollama_embeddings(self, texts: List[str], model: str = None) -> List[List[float]]:
        """
        使用 Ollama 本地模型获取 Embedding

        Args:
            texts: 文本列表
            model: 模型名称

        Returns:
            Embedding 向量列表
        """
        import ollama

        embedding_model = model or OLLAMA_MODEL
        embeddings = []
        for text in texts:
            response = ollama.embeddings(
                model=embedding_model,
                prompt=text,
                timeout=30
            )
            embeddings.append(response['embedding'])
        return embeddings

    def _get_openai_embeddings(self, texts: List[str], model: str = None) -> List[List[float]]:
        """
        使用 OpenAI API 获取 Embedding

        Args:
            texts: 文本列表
            model: 模型名称

        Returns:
            Embedding 向量列表
        """
        if not self.openai_client:
            raise ValueError("OpenAI 客户端未初始化")

        embedding_model = model or OPENAI_MODEL
        response = self.openai_client.embeddings.create(
            model=embedding_model,
            input=texts
        )
        return [item.embedding for item in response.data]

    def add_documents(self, doc_id: int, filename: str, file_path: str, kb_id: int = None) -> int:
        """
        添加文档到向量数据库

        Args:
            doc_id: 文档ID
            filename: 文件名
            file_path: 文件路径
            kb_id: 知识库ID（可选）

        Returns:
            添加的文本块数量
        """
        print(f"[DEBUG] add_documents: doc_id={doc_id}, kb_id={kb_id}")

        # 加载文档
        text = self.load_document(file_path)
        print(f"[DEBUG] text length: {len(text)}")

        # 分割文本
        chunks = self.split_text(text)
        print(f"[DEBUG] chunks count: {len(chunks)}")

        if not chunks:
            return 0

        # 获取 Embedding（传入 kb_id）
        embeddings = self.get_embeddings(chunks, kb_id)
        print(f"[DEBUG] embeddings count: {len(embeddings)}")

        # 创建集合（如果有 kb_id 用知识库集合，否则用文档集合）
        if kb_id:
            collection_name = f"kb_{kb_id}"
        else:
            collection_name = f"doc_{doc_id}"
        collection = self.chroma_client.get_or_create_collection(name=collection_name)

        # 添加文档到集合
        ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
        metadatas = [{"doc_id": doc_id, "filename": filename, "chunk_index": i} for i in range(len(chunks))]

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas
        )

        return len(chunks)

    def search(self, doc_id: int, query: str, top_k: int = 5, kb_id: int = None) -> List[Dict[str, Any]]:
        """
        搜索相关文档片段

        Args:
            doc_id: 文档ID
            query: 查询文本
            top_k: 返回结果数量
            kb_id: 知识库ID（可选）

        Returns:
            相关文档片段列表
        """
        # 获取查询的 Embedding（传入 kb_id）
        query_embedding = self.get_embeddings([query], kb_id)[0]

        # 获取集合
        if kb_id:
            collection_name = f"kb_{kb_id}"
        else:
            collection_name = f"doc_{doc_id}"
        collection = self.chroma_client.get_or_create_collection(name=collection_name)

        # 搜索相似文档
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )

        # 格式化结果
        documents = results.get('documents', [[]])[0]
        metadatas = results.get('metadatas', [[]])[0]
        distances = results.get('distances', [[]])[0]

        return [
            {
                "content": doc,
                "metadata": meta,
                "score": 1 - dist  # 转换为相似度分数
            }
            for doc, meta, dist in zip(documents, metadatas, distances)
        ]

    def search_by_kb(self, kb_id: int, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        在知识库中搜索相关文档片段

        Args:
            kb_id: 知识库ID
            query: 查询文本
            top_k: 返回结果数量

        Returns:
            相关文档片段列表
        """
        return self.search(doc_id=0, query=query, top_k=top_k, kb_id=kb_id)

    def delete_document(self, doc_id: int, kb_id: int = None):
        """
        删除文档的向量数据

        Args:
            doc_id: 文档ID
            kb_id: 知识库ID（可选）
        """
        if kb_id:
            collection_name = f"kb_{kb_id}"
            try:
                collection = self.chroma_client.get_or_create_collection(name=collection_name)
                # 删除该文档相关的所有 chunk
                doc_ids = [f"{doc_id}_{i}" for i in range(1000)]  # 假设最多1000个chunk
                try:
                    collection.delete(ids=doc_ids)
                except:
                    pass
            except Exception:
                pass
        else:
            collection_name = f"doc_{doc_id}"
            try:
                self.chroma_client.delete_collection(name=collection_name)
            except Exception:
                pass  # 集合不存在时忽略

    def rebuild_index(self, doc_id: int, filename: str, file_path: str, kb_id: int = None) -> int:
        """
        重建文档索引

        Args:
            doc_id: 文档ID
            filename: 文件名
            file_path: 文件路径
            kb_id: 知识库ID（可选）

        Returns:
            添加的文本块数量
        """
        # 先删除旧索引
        self.delete_document(doc_id, kb_id)
        # 重新添加
        return self.add_documents(doc_id, filename, file_path, kb_id)

    def stream_chat(self, doc_id: int, query: str, context_chunks: List[Dict[str, Any]], model: str = None, kb_id: int = None) -> Generator[str, None, None]:
        """
        流式生成回答

        Args:
            doc_id: 文档ID
            query: 用户问题
            context_chunks: 上下文文档片段
            model: 使用的模型（可选，默认使用环境变量配置）
            kb_id: 知识库ID（可选）

        生成:
            回答文本流
        """
        # 获取知识库配置或使用默认配置
        if kb_id:
            kb_settings = self._get_kb_settings(kb_id)
            chat_model = model or kb_settings.get('chat_model', CHAT_MODEL)
            system_prompt = kb_settings.get('system_prompt', SYSTEM_PROMPT_DEFAULT)
            temperature = kb_settings.get('temperature', TEMPERATURE_DEFAULT)
            top_p = kb_settings.get('top_p', TOP_P_DEFAULT)
        else:
            # 动态读取环境变量
            chat_model = model or os.getenv("CHAT_MODEL", CHAT_MODEL)
            system_prompt = os.getenv("SYSTEM_PROMPT", SYSTEM_PROMPT_DEFAULT)
            temperature = float(os.getenv("TEMPERATURE", str(TEMPERATURE_DEFAULT)))
            top_p = float(os.getenv("TOP_P", str(TOP_P_DEFAULT)))

        # 构建上下文
        context = "\n\n".join([
            f"相关文档片段 {i+1}:\n{chunk['content']}"
            for i, chunk in enumerate(context_chunks)
        ])

        # 构建提示词
        prompt = f"""请根据以下上下文信息回答用户的问题。如果上下文中没有相关信息，请说明无法从提供的内容中找到答案。

上下文信息：
{context}

用户问题：{query}

回答："""

        # 动态判断：优先使用云API（如果配置了 API_KEY）
        use_cloud = bool(os.getenv("OPENAI_API_KEY"))

        if use_cloud:
            # 使用 OpenAI API 流式生成
            response = self.openai_client.chat.completions.create(
                model=chat_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                stream=True,
                temperature=temperature,
                top_p=top_p
            )

            for chunk in response:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        else:
            # 使用本地模型生成回答（简化处理）
            import ollama

            # 使用 deepseek-r1 模型（需要提前下载）
            chat_model = model or os.getenv("OLLAMA_CHAT_MODEL", "deepseek-r1:1.5b")

            # 由于 Ollama 不支持流式输出，我们模拟流式效果
            response = ollama.generate(
                model=chat_model,
                prompt=prompt,
                stream=False,
                options={
                    "temperature": temperature,
                    "top_p": top_p
                }
            )
            # 逐字 yield 模拟流式输出
            for char in response['response']:
                yield char


# 创建全局 RAG 服务实例
rag_service = RAGService()