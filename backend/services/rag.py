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

# 获取环境变量配置
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4o")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mxbai-embed-large")
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma")
SYSTEM_PROMPT = os.getenv("SYSTEM_PROMPT", "你是一个有帮助的AI助手，请根据提供的上下文信息回答用户的问题。")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.7"))
TOP_P = float(os.getenv("TOP_P", "0.9"))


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

        # 判断使用哪种 Embedding 方式
        self.use_local_embedding = not bool(OPENAI_API_KEY)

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

    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        获取文本的 Embedding 向量

        Args:
            texts: 文本列表

        Returns:
            Embedding 向量列表
        """
        if self.use_local_embedding:
            return self._get_ollama_embeddings(texts)
        else:
            return self._get_openai_embeddings(texts)

    def _get_ollama_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        使用 Ollama 本地模型获取 Embedding

        Args:
            texts: 文本列表

        Returns:
            Embedding 向量列表
        """
        import ollama

        embeddings = []
        for text in texts:
            response = ollama.embeddings(
                model=OLLAMA_MODEL,
                prompt=text,
                timeout=30
            )
            embeddings.append(response['embedding'])
        return embeddings

    def _get_openai_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        使用 OpenAI API 获取 Embedding

        Args:
            texts: 文本列表

        Returns:
            Embedding 向量列表
        """
        if not self.openai_client:
            raise ValueError("OpenAI 客户端未初始化")

        response = self.openai_client.embeddings.create(
            model="text-embedding-v3",
            input=texts
        )
        return [item.embedding for item in response.data]

    def add_documents(self, doc_id: int, filename: str, file_path: str) -> int:
        """
        添加文档到向量数据库

        Args:
            doc_id: 文档ID
            filename: 文件名
            file_path: 文件路径

        Returns:
            添加的文本块数量
        """
        # 加载文档
        text = self.load_document(file_path)

        # 分割文本
        chunks = self.split_text(text)

        if not chunks:
            return 0

        # 获取 Embedding
        embeddings = self.get_embeddings(chunks)

        # 创建集合（以文档ID命名）
        collection_name = f"doc_{doc_id}"
        collection = self.chroma_client.get_or_create_collection(name=collection_name)

        # 添加文档到集合
        ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
        metadatas = [{"filename": filename, "chunk_index": i} for i in range(len(chunks))]

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas
        )

        return len(chunks)

    def search(self, doc_id: int, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        搜索相关文档片段

        Args:
            doc_id: 文档ID
            query: 查询文本
            top_k: 返回结果数量

        Returns:
            相关文档片段列表
        """
        # 获取查询的 Embedding
        query_embedding = self.get_embeddings([query])[0]

        # 获取集合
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

    def delete_document(self, doc_id: int):
        """
        删除文档的向量数据

        Args:
            doc_id: 文档ID
        """
        collection_name = f"doc_{doc_id}"
        try:
            self.chroma_client.delete_collection(name=collection_name)
        except Exception:
            pass  # 集合不存在时忽略

    def stream_chat(self, doc_id: int, query: str, context_chunks: List[Dict[str, Any]], model: str = None) -> Generator[str, None, None]:
        """
        流式生成回答

        Args:
            doc_id: 文档ID
            query: 用户问题
            context_chunks: 上下文文档片段
            model: 使用的模型（可选，默认使用环境变量配置）

        生成:
            回答文本流
        """
        # 动态读取环境变量（确保获取最新配置）
        chat_model = model or os.getenv("CHAT_MODEL", "gpt-4o")
        system_prompt = os.getenv("SYSTEM_PROMPT", "你是一个有帮助的AI助手，请根据提供的上下文信息回答用户的问题。")
        temperature = float(os.getenv("TEMPERATURE", "0.7"))
        top_p = float(os.getenv("TOP_P", "0.9"))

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

        if self.use_local_embedding:
            # 使用本地模型生成回答（简化处理）
            import ollama

            # 由于 Ollama 不支持流式输出，我们模拟流式效果
            response = ollama.generate(
                model="qwen2.5",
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
        else:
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


# 创建全局 RAG 服务实例
rag_service = RAGService()