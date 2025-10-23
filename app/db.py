import os
from dotenv import load_dotenv
from typing import Optional
from pydantic import BaseModel, HttpUrl
from datetime import datetime
from enum import Enum
import uuid

# SQLAlchemy импорты
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from app.models import Base, AnalysisLink, AnalysisResult, Lead, AnalysisMode, AnalysisStatus

# Загружаем переменные окружения из .env файла
def load_env_file():
    """Загружает .env файл с поддержкой разных кодировок"""
    env_path = ".env"
    if not os.path.exists(env_path):
        print(".env файл не найден, используются значения по умолчанию")
        return
    
    # Пробуем разные кодировки
    encodings = ['utf-8', 'utf-8-sig', 'cp1251', 'latin-1', 'iso-8859-1']
    
    for encoding in encodings:
        try:
            with open(env_path, 'r', encoding=encoding) as f:
                content = f.read()
            
            # Парсим содержимое вручную
            for line in content.split('\n'):
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()
            
            print(f".env файл успешно загружен с кодировкой {encoding}")
            return
            
        except UnicodeDecodeError:
            continue
        except Exception as e:
            print(f"Ошибка при загрузке .env с кодировкой {encoding}: {e}")
            continue
    
    print("Не удалось загрузить .env файл ни с одной кодировкой")
    print("Используются значения по умолчанию")

# Загружаем .env файл
load_env_file()

class Settings:
    """Настройки приложения из переменных окружения"""
    
    def __init__(self):
        # API ключи для LLM сервисов
        self.OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
        # База URL OpenAI (может быть проксирована)
        self.OPENAI_API_BASE = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
        
        # Настройки базы данных
        self.DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./legal_checker.db")
        
        # Настройки приложения
        self.DEBUG = os.getenv("DEBUG", "False").lower() == "true"
        self.SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
        
        # Настройки сервера
        self.HOST = os.getenv("HOST", "127.0.0.1")
        self.PORT = int(os.getenv("PORT", "8002"))
        
        # Настройки LLM
        self.DEFAULT_LLM_PROVIDER = os.getenv("DEFAULT_LLM_PROVIDER", "openai")
        self.LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.1"))
        # GigaChat
        self.GIGACHAT_AUTH_KEY = os.getenv("GIGACHAT_AUTH_KEY")
        self.GIGACHAT_OAUTH_URL = os.getenv("GIGACHAT_OAUTH_URL", "https://ngw.devices.sberbank.ru:9443/api/v2/oauth")
        self.GIGACHAT_API_BASE = os.getenv("GIGACHAT_API_BASE", "https://gigachat.devices.sberbank.ru/api/v1")
        self.GIGACHAT_SCOPE = os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_PERS")
        self.GIGACHAT_VERIFY_SSL = os.getenv("GIGACHAT_VERIFY_SSL", "true").lower() == "true"
        self.GIGACHAT_CA_BUNDLE = os.getenv("GIGACHAT_CA_BUNDLE")
        
        # Настройки векторной базы
        self.VECTOR_DB_PATH = os.getenv("VECTOR_DB_PATH", "./vector/chroma_db")
        
        # Настройки ссылок
        self.DEFAULT_LINK_TTL_HOURS = int(os.getenv("DEFAULT_LINK_TTL_HOURS", "24"))
        self.MAX_LINK_TTL_HOURS = int(os.getenv("MAX_LINK_TTL_HOURS", "168"))  # 7 дней

        # Прокси (используется для исходящих HTTP(S) запросов, включая OpenAI)
        # Пример: http://user:pass@host:port или socks5h://user:pass@host:port
        self.PROXY_URL = os.getenv("PROXY_URL")
    
    def validate_api_keys(self) -> dict:
        """Проверка доступности API ключей"""
        return {
            "gigachat": bool(self.GIGACHAT_AUTH_KEY),
            "any_available": bool(self.GIGACHAT_AUTH_KEY)
        }
    
    def get_llm_config(self) -> dict:
        """Получение конфигурации LLM"""
        return {
            "provider": self.DEFAULT_LLM_PROVIDER,
            "temperature": self.LLM_TEMPERATURE,
            "available_providers": self.validate_api_keys()
        }

    def get_requests_proxies(self) -> Optional[dict]:
        """Словарь прокси для библиотеки requests"""
        if self.PROXY_URL:
            return {"http": self.PROXY_URL, "https": self.PROXY_URL}
        return None

# Создаём глобальный экземпляр настроек
settings = Settings()

# Отладочная информация о загруженных переменных
print("Загруженные переменные окружения:")
print(f"   Провайдер LLM: {settings.DEFAULT_LLM_PROVIDER}")
print(f"   GIGACHAT_AUTH_KEY: {'Да' if getattr(settings,'GIGACHAT_AUTH_KEY', None) else 'Нет'}")
print(f"   HOST: {settings.HOST}")
print(f"   PORT: {settings.PORT}")
print(f"   DATABASE_URL: {settings.DATABASE_URL}")

# Инициализация SQLAlchemy
engine = None
SessionLocal = None

def init_database():
    """Инициализирует подключение к базе данных"""
    global engine, SessionLocal
    
    try:
        # Создаем движок
        engine = create_engine(
            settings.DATABASE_URL,
            echo=settings.DEBUG,  # Логирование SQL запросов в debug режиме
            pool_pre_ping=True,   # Проверка соединения перед использованием
            pool_recycle=3600     # Пересоздание соединений каждый час
        )
        
        # Создаем фабрику сессий
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        
        # Создаем таблицы
        Base.metadata.create_all(bind=engine)
        
        print("База данных инициализирована успешно")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка инициализации базы данных: {e}")
        return False

def get_db() -> Session:
    """Получает сессию базы данных"""
    if SessionLocal is None:
        raise RuntimeError("База данных не инициализирована. Вызовите init_database()")
    
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_db_sync() -> Session:
    """Получает синхронную сессию базы данных"""
    if SessionLocal is None:
        raise RuntimeError("База данных не инициализирована. Вызовите init_database()")
    
    return SessionLocal()

# Инициализируем базу данных при импорте модуля
if not init_database():
    print("Предупреждение: База данных не инициализирована")

# Модели данных для API
class GenerateLinkRequest(BaseModel):
    """Запрос на генерацию ссылки"""
    url: Optional[HttpUrl] = None
    mode: AnalysisMode
    ttl_hours: Optional[int] = None

class GenerateLinkResponse(BaseModel):
    """Ответ с сгенерированной ссылкой"""
    uuid: str
    link: str
    expires_at: datetime
    remaining_hours: float

class AnalysisResult(BaseModel):
    """Результат анализа"""
    uuid: str
    url: str
    status: str
    violations: list
    recommendations: list
    sources: list
    created_at: datetime

# Функции для работы с ссылками
def create_analysis_link(
    db: Session,
    mode: AnalysisMode,
    created_by: str,
    url: Optional[str] = None,
    ttl_hours: Optional[int] = None
) -> AnalysisLink:
    """Создает новую ссылку для анализа"""
    
    # Создаем ссылку (ttl_hours игнорируется, используется значение по умолчанию)
    link = AnalysisLink(
        mode=mode,
        url=url,
        created_by=created_by
    )
    
    try:
        db.add(link)
        db.commit()
        db.refresh(link)
        print(f"✅ Создана ссылка анализа: {link.uuid}")
        return link
    except SQLAlchemyError as e:
        db.rollback()
        print(f"❌ Ошибка создания ссылки: {e}")
        raise

def get_analysis_link_by_uuid(db: Session, uuid: str) -> Optional[AnalysisLink]:
    """Получает ссылку анализа по UUID"""
    try:
        link = db.query(AnalysisLink).filter(AnalysisLink.uuid == uuid).first()
        return link
    except SQLAlchemyError as e:
        print(f"❌ Ошибка получения ссылки: {e}")
        return None

def validate_link_access(db: Session, uuid: str) -> tuple[bool, Optional[AnalysisLink], str]:
    """Проверяет доступность ссылки для анализа"""
    
    # Получаем ссылку
    link = get_analysis_link_by_uuid(db, uuid)
    if not link:
        return False, None, "Ссылка не найдена"
    
    # Проверяем срок действия
    if link.is_expired():
        # Обновляем статус
        link.status = AnalysisStatus.EXPIRED
        try:
            db.commit()
        except SQLAlchemyError:
            db.rollback()
        
        return False, link, "Ссылка истекла"
    
    # Проверяем статус
    if link.status == AnalysisStatus.EXPIRED:
        return False, link, "Ссылка истекла"
    
    return True, link, "OK"

def cleanup_expired_links(db: Session) -> int:
    """Очищает истекшие ссылки"""
    try:
        # Находим истекшие ссылки
        expired_links = db.query(AnalysisLink).filter(
            AnalysisLink.expires_at < datetime.utcnow()
        ).all()
        
        count = 0
        for link in expired_links:
            link.status = AnalysisStatus.EXPIRED
            count += 1
        
        if count > 0:
            db.commit()
            print(f"✅ Помечено {count} истекших ссылок")
        
        return count
        
    except SQLAlchemyError as e:
        db.rollback()
        print(f"❌ Ошибка очистки истекших ссылок: {e}")
        return 0

# Функции для работы с лидами
def create_lead(db: Session, link_uuid: str, contact: str, consent: bool) -> Lead:
    """Создает новый лид в базе данных"""
    try:
        lead = Lead(
            link_uuid=link_uuid,
            contact=contact,
            consent=consent
        )
        
        db.add(lead)
        db.commit()
        db.refresh(lead)
        
        print(f"✅ Лид успешно сохранен в БД с ID: {lead.id}")
        print(f"   UUID анализа: {link_uuid}")
        print(f"   Контакт: {contact}")
        print(f"   Согласие: {consent}")
        
        return lead
        
    except SQLAlchemyError as e:
        db.rollback()
        print(f"❌ Ошибка сохранения лида в БД: {e}")
        raise

def update_analysis_link_url(db: Session, uuid: str, new_url: str) -> Optional[AnalysisLink]:
    """Обновляет URL ссылки анализа"""
    try:
        link = get_analysis_link_by_uuid(db, uuid)
        if not link:
            return None
        
        old_url = link.url
        link.url = new_url.strip()
        
        # Сбрасываем статус анализа, так как URL изменился
        link.status = AnalysisStatus.PENDING
        
        db.commit()
        db.refresh(link)
        
        print(f"✅ URL ссылки обновлен: {old_url} -> {new_url}")
        return link
        
    except SQLAlchemyError as e:
        db.rollback()
        print(f"❌ Ошибка обновления URL ссылки: {e}")
        return None

def get_leads_from_db(db: Session) -> list[Lead]:
    """Получает все лиды из базы данных"""
    try:
        leads = db.query(Lead).order_by(Lead.created_at.desc()).all()
        return leads
    except SQLAlchemyError as e:
        print(f"❌ Ошибка получения лидов из БД: {e}")
        return []

def get_lead_by_id(db: Session, lead_id: int) -> Optional[Lead]:
    """Получает лид по ID"""
    try:
        lead = db.query(Lead).filter(Lead.id == lead_id).first()
        return lead
    except SQLAlchemyError as e:
        print(f"❌ Ошибка получения лида по ID: {e}")
        return None

def get_leads_by_analysis_uuid(db: Session, analysis_uuid: str) -> list[Lead]:
    """Получает лиды по UUID анализа"""
    try:
        leads = db.query(Lead).filter(Lead.link_uuid == analysis_uuid).all()
        return leads
    except SQLAlchemyError as e:
        print(f"❌ Ошибка получения лидов по UUID анализа: {e}")
        return []

def delete_lead(db: Session, lead_id: int) -> bool:
    """Удаляет лид по ID"""
    try:
        lead = db.query(Lead).filter(Lead.id == lead_id).first()
        if lead:
            db.delete(lead)
            db.commit()
            print(f"✅ Лид с ID {lead_id} удален из БД")
            return True
        return False
    except SQLAlchemyError as e:
        db.rollback()
        print(f"❌ Ошибка удаления лида: {e}")
        return False
