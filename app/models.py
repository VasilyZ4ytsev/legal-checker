"""
SQLAlchemy модели для базы данных (упрощенная версия для MVP)
"""
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import enum
import uuid

Base = declarative_base()

class AnalysisMode(str, enum.Enum):
    """Режимы анализа"""
    MANAGER = "manager"           # Менеджер может анализировать любые сайты
    CLIENT_PRESET = "client_preset"  # Клиент анализирует только предустановленный сайт

class AnalysisStatus(str, enum.Enum):
    """Статусы анализа"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"

class AnalysisLink(Base):
    """Модель ссылки для анализа (упрощенная)"""
    __tablename__ = "analysis_links"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, nullable=False)
    mode = Column(SQLEnum(AnalysisMode), nullable=False)
    url = Column(String(500), nullable=True)  # NULL для client_input режима
    created_by = Column(String(50), nullable=False)  # Просто строка, не связь
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)
    is_active = Column(Boolean, default=True)
    status = Column(SQLEnum(AnalysisStatus), default=AnalysisStatus.PENDING)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.uuid:
            self.uuid = str(uuid.uuid4())
        if not self.expires_at:
            from datetime import timedelta
            self.expires_at = datetime.utcnow() + timedelta(hours=24)
    
    def is_expired(self) -> bool:
        """Проверяет, истекла ли ссылка"""
        return datetime.utcnow() > self.expires_at
    
    def get_remaining_time(self):
        """Возвращает оставшееся время действия"""
        return self.expires_at - datetime.utcnow()
    
    def to_dict(self):
        """Преобразует объект в словарь"""
        return {
            "uuid": self.uuid,
            "mode": self.mode.value,
            "url": self.url,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "is_active": self.is_active,
            "status": self.status.value
        }

class AnalysisResult(Base):
    """Модель результата анализа (упрощенная)"""
    __tablename__ = "analysis_results"
    
    id = Column(Integer, primary_key=True, index=True)
    link_uuid = Column(String(36), ForeignKey("analysis_links.uuid"), nullable=False)
    url = Column(String(500), nullable=False)
    status = Column(SQLEnum(AnalysisStatus), default=AnalysisStatus.PENDING)
    status_message = Column(String(500), nullable=True)
    summary = Column(Text, nullable=True)
    compliance_score = Column(Integer, nullable=True)  # 0-100
    violations = Column(Text, nullable=True)  # JSON строка
    recommendations = Column(Text, nullable=True)  # JSON строка
    sources = Column(Text, nullable=True)  # JSON строка
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

class Lead(Base):
    """Модель лида (клиента) - упрощенная"""
    __tablename__ = "leads"
    
    id = Column(Integer, primary_key=True, index=True)
    link_uuid = Column(String(36), ForeignKey("analysis_links.uuid"), nullable=False)
    name = Column(String(100), nullable=True)
    email = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=True)
    company = Column(String(200), nullable=True)
    position = Column(String(100), nullable=True)
    contact = Column(String(100), nullable=False)  # Основной контакт
    consent = Column(Boolean, default=False)  # Согласие на обработку
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Преобразует объект в словарь"""
        return {
            "lead_id": self.id,
            "uuid": self.link_uuid,
            "contact": self.contact,
            "consent": self.consent,
            "created_at": self.created_at.isoformat(),
            "status": "new"  # Для совместимости с текущим API
        }
