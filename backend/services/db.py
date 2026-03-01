"""
数据库服务模块
提供 SQLite 数据库的初始化和操作功能
"""
import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

# 创建 SQLAlchemy 基类
Base = declarative_base()


class KnowledgeBase(Base):
    """知识库表模型"""
    __tablename__ = 'knowledge_bases'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)  # 知识库名称
    description = Column(Text, nullable=True)  # 描述
    type = Column(String(20), default='independent')  # 'independent'(独立) 或 'grouped'(分组)
    created_at = Column(DateTime, default=datetime.now)  # 创建时间

    # 关联文档
    documents = relationship("Document", back_populates="knowledge_base", cascade="all, delete-orphan")
    # 关联配置
    settings = relationship("KnowledgeBaseSettings", back_populates="knowledge_base", uselist=False, cascade="all, delete-orphan")


class Tag(Base):
    """标签表模型"""
    __tablename__ = 'tags'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False, unique=True)  # 标签名称
    color = Column(String(20), default='#3B82F6')  # 标签颜色

    # 关联文档标签
    document_tags = relationship("DocumentTag", back_populates="tag", cascade="all, delete-orphan")


class DocumentTag(Base):
    """文档标签关联表模型"""
    __tablename__ = 'document_tags'

    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False)
    tag_id = Column(Integer, ForeignKey('tags.id'), nullable=False)

    # 关联
    document = relationship("Document", back_populates="document_tags")
    tag = relationship("Tag", back_populates="document_tags")


class KnowledgeBaseSettings(Base):
    """知识库配置表模型"""
    __tablename__ = 'knowledge_base_settings'

    id = Column(Integer, primary_key=True, autoincrement=True)
    knowledge_base_id = Column(Integer, ForeignKey('knowledge_bases.id'), nullable=False, unique=True)
    chat_model = Column(String(50), default='gpt-4o')  # 聊天模型
    embedding_model = Column(String(50), default='text-embedding-v3')  # 向量模型
    system_prompt = Column(Text, default='你是一个有帮助的AI助手，请根据提供的上下文信息回答用户的问题。')  # 系统提示词
    temperature = Column(Float, default=0.7)  # 温度参数
    top_p = Column(Float, default=0.9)  # top_p 参数

    # 关联
    knowledge_base = relationship("KnowledgeBase", back_populates="settings")


class Document(Base):
    """文档表模型"""
    __tablename__ = 'documents'

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(500), nullable=False)  # 文件名
    knowledge_base_id = Column(Integer, ForeignKey('knowledge_bases.id'), nullable=True)  # 知识库ID
    file_path = Column(String(500), nullable=True)  # 文件存储路径
    created_at = Column(DateTime, default=datetime.now)  # 创建时间

    # 关联知识库
    knowledge_base = relationship("KnowledgeBase", back_populates="documents")
    # 关联对话历史
    conversations = relationship("Conversation", back_populates="document", cascade="all, delete-orphan")
    # 关联标签
    document_tags = relationship("DocumentTag", back_populates="document", cascade="all, delete-orphan")


class Conversation(Base):
    """对话历史表模型"""
    __tablename__ = 'conversations'

    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=True)  # 关联文档ID
    question = Column(Text, nullable=False)  # 用户问题
    answer = Column(Text, nullable=True)  # AI 回答
    created_at = Column(DateTime, default=datetime.now)  # 创建时间

    # 关联文档
    document = relationship("Document", back_populates="conversations")


class DBService:
    """数据库服务类"""

    def __init__(self, db_path: str = "data/rag.db"):
        """
        初始化数据库服务

        Args:
            db_path: 数据库文件路径
        """
        # 确保目录存在
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

        # 创建数据库引擎
        self.engine = create_engine(f"sqlite:///{db_path}", echo=False)

        # 创建所有表
        Base.metadata.create_all(self.engine)

        # 创建会话工厂
        self.SessionLocal = sessionmaker(bind=self.engine)

    def get_session(self):
        """获取数据库会话"""
        return self.SessionLocal()

    def get_all_documents(self, kb_id: int = None):
        """获取文档列表，可按知识库筛选"""
        session = self.get_session()
        try:
            query = session.query(Document).order_by(Document.created_at.desc())
            if kb_id is not None:
                query = query.filter(Document.knowledge_base_id == kb_id)
            return query.all()
        finally:
            session.close()

    def get_document(self, doc_id: int):
        """获取单个文档"""
        session = self.get_session()
        try:
            return session.query(Document).filter(Document.id == doc_id).first()
        finally:
            session.close()

    def add_document(self, filename: str, knowledge_base_id: int = None, file_path: str = None) -> int:
        """添加文档记录"""
        session = self.get_session()
        try:
            doc = Document(filename=filename, knowledge_base_id=knowledge_base_id, file_path=file_path)
            session.add(doc)
            session.commit()
            return doc.id
        finally:
            session.close()

    def delete_document(self, doc_id: int):
        """
        删除文档记录

        Args:
            doc_id: 文档ID
        """
        session = self.get_session()
        try:
            doc = session.query(Document).filter(Document.id == doc_id).first()
            if doc:
                session.delete(doc)
                session.commit()
        finally:
            session.close()

    def add_conversation(self, document_id: int, question: str, answer: str = None) -> int:
        """
        添加对话记录

        Args:
            document_id: 文档ID
            question: 用户问题
            answer: AI 回答

        Returns:
            对话ID
        """
        session = self.get_session()
        try:
            conv = Conversation(document_id=document_id, question=question, answer=answer)
            session.add(conv)
            session.commit()
            return conv.id
        finally:
            session.close()

    def update_conversation(self, conv_id: int, answer: str):
        """
        更新对话的回答内容

        Args:
            conv_id: 对话ID
            answer: AI 回答
        """
        session = self.get_session()
        try:
            conv = session.query(Conversation).filter(Conversation.id == conv_id).first()
            if conv:
                conv.answer = answer
                session.commit()
        finally:
            session.close()

    def get_all_conversations(self):
        """获取所有对话历史"""
        session = self.get_session()
        try:
            return session.query(Conversation).order_by(Conversation.created_at.desc()).all()
        finally:
            session.close()

    def get_conversation(self, conv_id: int):
        """
        获取单条对话记录

        Args:
            conv_id: 对话ID

        Returns:
            对话对象
        """
        session = self.get_session()
        try:
            return session.query(Conversation).filter(Conversation.id == conv_id).first()
        finally:
            session.close()


# 创建全局数据库服务实例
db_service = DBService()


# ==================== 知识库相关方法 ====================

def get_all_knowledge_bases(self):
    """获取所有知识库列表"""
    session = self.get_session()
    try:
        return session.query(KnowledgeBase).order_by(KnowledgeBase.created_at.desc()).all()
    finally:
        session.close()


def get_knowledge_base(self, kb_id: int):
    """获取指定知识库"""
    session = self.get_session()
    try:
        return session.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
    finally:
        session.close()


def create_knowledge_base(self, name: str, description: str = None, kb_type: str = 'independent') -> int:
    """创建知识库"""
    session = self.get_session()
    try:
        kb = KnowledgeBase(name=name, description=description, type=kb_type)
        session.add(kb)
        session.commit()
        # 创建默认配置
        settings = KnowledgeBaseSettings(knowledge_base_id=kb.id)
        session.add(settings)
        session.commit()
        return kb.id
    finally:
        session.close()


def update_knowledge_base(self, kb_id: int, name: str = None, description: str = None, kb_type: str = None):
    """更新知识库"""
    session = self.get_session()
    try:
        kb = session.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        if kb:
            if name is not None:
                kb.name = name
            if description is not None:
                kb.description = description
            if kb_type is not None:
                kb.type = kb_type
            session.commit()
    finally:
        session.close()


def delete_knowledge_base(self, kb_id: int):
    """删除知识库"""
    session = self.get_session()
    try:
        kb = session.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        if kb:
            session.delete(kb)
            session.commit()
    finally:
        session.close()


# ==================== 标签相关方法 ====================

def get_all_tags(self):
    """获取所有标签"""
    session = self.get_session()
    try:
        return session.query(Tag).all()
    finally:
        session.close()


def create_tag(self, name: str, color: str = '#3B82F6') -> int:
    """创建标签"""
    session = self.get_session()
    try:
        tag = Tag(name=name, color=color)
        session.add(tag)
        session.commit()
        return tag.id
    finally:
        session.close()


def delete_tag(self, tag_id: int):
    """删除标签"""
    session = self.get_session()
    try:
        tag = session.query(Tag).filter(Tag.id == tag_id).first()
        if tag:
            session.delete(tag)
            session.commit()
    finally:
        session.close()


# ==================== 文档标签关联方法 ====================

def add_tag_to_document(self, doc_id: int, tag_id: int):
    """为文档添加标签"""
    session = self.get_session()
    try:
        # 检查是否已存在
        existing = session.query(DocumentTag).filter(
            DocumentTag.document_id == doc_id,
            DocumentTag.tag_id == tag_id
        ).first()
        if not existing:
            doc_tag = DocumentTag(document_id=doc_id, tag_id=tag_id)
            session.add(doc_tag)
            session.commit()
    finally:
        session.close()


def remove_tag_from_document(self, doc_id: int, tag_id: int):
    """移除文档的标签"""
    session = self.get_session()
    try:
        doc_tag = session.query(DocumentTag).filter(
            DocumentTag.document_id == doc_id,
            DocumentTag.tag_id == tag_id
        ).first()
        if doc_tag:
            session.delete(doc_tag)
            session.commit()
    finally:
        session.close()


def get_document_tags(self, doc_id: int):
    """获取文档的所有标签"""
    session = self.get_session()
    try:
        doc_tags = session.query(DocumentTag).filter(DocumentTag.document_id == doc_id).all()
        return [dt.tag for dt in doc_tags if dt.tag]
    finally:
        session.close()


# ==================== 知识库配置相关方法 ====================

def get_knowledge_base_settings(self, kb_id: int):
    """获取知识库配置"""
    session = self.get_session()
    try:
        return session.query(KnowledgeBaseSettings).filter(
            KnowledgeBaseSettings.knowledge_base_id == kb_id
        ).first()
    finally:
        session.close()


def update_knowledge_base_settings(self, kb_id: int, chat_model: str = None, embedding_model: str = None,
                                     system_prompt: str = None, temperature: float = None, top_p: float = None):
    """更新知识库配置"""
    session = self.get_session()
    try:
        settings = session.query(KnowledgeBaseSettings).filter(
            KnowledgeBaseSettings.knowledge_base_id == kb_id
        ).first()
        if settings:
            if chat_model is not None:
                settings.chat_model = chat_model
            if embedding_model is not None:
                settings.embedding_model = embedding_model
            if system_prompt is not None:
                settings.system_prompt = system_prompt
            if temperature is not None:
                settings.temperature = temperature
            if top_p is not None:
                settings.top_p = top_p
            session.commit()
    finally:
        session.close()


