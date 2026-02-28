"""
数据库服务模块
提供 SQLite 数据库的初始化和操作功能
"""
import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

# 创建 SQLAlchemy 基类
Base = declarative_base()


class Document(Base):
    """文档表模型"""
    __tablename__ = 'documents'

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(500), nullable=False)  # 文件名
    created_at = Column(DateTime, default=datetime.now)  # 创建时间

    # 关联对话历史
    conversations = relationship("Conversation", back_populates="document", cascade="all, delete-orphan")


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

    def add_document(self, filename: str) -> int:
        """
        添加文档记录

        Args:
            filename: 文件名

        Returns:
            文档ID
        """
        session = self.get_session()
        try:
            doc = Document(filename=filename)
            session.add(doc)
            session.commit()
            return doc.id
        finally:
            session.close()

    def get_all_documents(self):
        """获取所有文档列表"""
        session = self.get_session()
        try:
            return session.query(Document).order_by(Document.created_at.desc()).all()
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