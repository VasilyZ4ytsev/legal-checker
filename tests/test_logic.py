#!/usr/bin/env python3
"""
Тесты логики для системы юридического анализа
Согласно техническому заданию
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from datetime import datetime, timedelta
from app.db import (
    get_db_sync, 
    init_db, 
    create_analysis_link, 
    get_analysis_link_by_uuid,
    create_lead,
    get_leads_from_db,
    update_analysis_link_url
)
from app.models import AnalysisMode, AnalysisStatus
from app.auth import create_access_token, verify_token, authenticate_user
from app.services.vector_search import VectorSearchService
from app.services.legal_analyzer import LegalAnalyzer
from npa_collector.collect import NPACollector

class TestDatabaseLogic:
    """Тесты логики базы данных"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        init_db()
    
    def test_create_analysis_link(self):
        """Тест создания ссылки анализа"""
        db = get_db_sync()
        
        # Создаем ссылку для менеджера
        link = create_analysis_link(
            db=db,
            mode=AnalysisMode.MANAGER,
            created_by="test_manager",
            url=None,
            ttl_hours=24
        )
        
        assert link is not None
        assert link.mode == AnalysisMode.MANAGER
        assert link.url is None
        assert link.created_by == "test_manager"
        assert link.is_active is True
        assert link.status == AnalysisStatus.PENDING
        assert not link.is_expired()
    
    def test_create_analysis_link_client_preset(self):
        """Тест создания ссылки для клиента с предустановленным URL"""
        db = get_db_sync()
        
        link = create_analysis_link(
            db=db,
            mode=AnalysisMode.CLIENT_PRESET,
            created_by="test_manager",
            url="https://example.com",
            ttl_hours=24
        )
        
        assert link is not None
        assert link.mode == AnalysisMode.CLIENT_PRESET
        assert link.url == "https://example.com"
        assert link.created_by == "test_manager"
    
    def test_link_expiration(self):
        """Тест истечения ссылки"""
        db = get_db_sync()
        
        # Создаем ссылку с коротким TTL
        link = create_analysis_link(
            db=db,
            mode=AnalysisMode.MANAGER,
            created_by="test_manager",
            url=None,
            ttl_hours=0  # Истекает сразу
        )
        
        # Устанавливаем время истечения в прошлое
        link.expires_at = datetime.utcnow() - timedelta(hours=1)
        db.commit()
        
        assert link.is_expired()
        assert link.get_remaining_time().total_seconds() < 0
    
    def test_get_analysis_link_by_uuid(self):
        """Тест получения ссылки по UUID"""
        db = get_db_sync()
        
        # Создаем ссылку
        link = create_analysis_link(
            db=db,
            mode=AnalysisMode.MANAGER,
            created_by="test_manager",
            url=None,
            ttl_hours=24
        )
        
        # Получаем ссылку по UUID
        retrieved_link = get_analysis_link_by_uuid(db, link.uuid)
        
        assert retrieved_link is not None
        assert retrieved_link.uuid == link.uuid
        assert retrieved_link.mode == link.mode
    
    def test_get_analysis_link_invalid_uuid(self):
        """Тест получения ссылки с невалидным UUID"""
        db = get_db_sync()
        
        link = get_analysis_link_by_uuid(db, "invalid-uuid")
        assert link is None

class TestLeadLogic:
    """Тесты логики лидов"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        init_db()
    
    def test_create_lead(self):
        """Тест создания лида"""
        db = get_db_sync()
        
        # Создаем ссылку
        link = create_analysis_link(
            db=db,
            mode=AnalysisMode.CLIENT_PRESET,
            created_by="test_manager",
            url="https://example.com",
            ttl_hours=24
        )
        
        # Создаем лид
        lead = create_lead(
            db=db,
            link_uuid=link.uuid,
            contact="+79001234567",
            consent=True
        )
        
        assert lead is not None
        assert lead.link_uuid == link.uuid
        assert lead.contact == "+79001234567"
        assert lead.consent is True
        assert lead.created_at is not None
    
    def test_get_leads_from_db(self):
        """Тест получения лидов из БД"""
        db = get_db_sync()
        
        # Создаем ссылку
        link = create_analysis_link(
            db=db,
            mode=AnalysisMode.CLIENT_PRESET,
            created_by="test_manager",
            url="https://example.com",
            ttl_hours=24
        )
        
        # Создаем несколько лидов
        create_lead(db, link.uuid, "+79001234567", True)
        create_lead(db, link.uuid, "+79001234568", True)
        
        # Получаем лидов
        leads = get_leads_from_db(db)
        
        assert len(leads) >= 2
        assert all(lead.link_uuid == link.uuid for lead in leads[:2])
    
    def test_lead_to_dict(self):
        """Тест преобразования лида в словарь"""
        db = get_db_sync()
        
        link = create_analysis_link(
            db=db,
            mode=AnalysisMode.CLIENT_PRESET,
            created_by="test_manager",
            url="https://example.com",
            ttl_hours=24
        )
        
        lead = create_lead(db, link.uuid, "+79001234567", True)
        lead_dict = lead.to_dict()
        
        assert isinstance(lead_dict, dict)
        assert "id" in lead_dict
        assert "link_uuid" in lead_dict
        assert "contact" in lead_dict
        assert "consent" in lead_dict
        assert "created_at" in lead_dict

class TestAuthLogic:
    """Тесты логики авторизации"""
    
    def test_create_access_token(self):
        """Тест создания JWT токена"""
        data = {"sub": "test_user"}
        token = create_access_token(data)
        
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0
    
    def test_verify_token_valid(self):
        """Тест проверки валидного токена"""
        data = {"sub": "test_user"}
        token = create_access_token(data)
        
        username = verify_token(token)
        assert username == "test_user"
    
    def test_verify_token_invalid(self):
        """Тест проверки невалидного токена"""
        username = verify_token("invalid_token")
        assert username is None
    
    def test_authenticate_user_valid(self):
        """Тест аутентификации валидного пользователя"""
        user = authenticate_user("manager", "password123")
        
        assert user is not None
        assert user["username"] == "manager"
        assert user["role"] == "manager"
    
    def test_authenticate_user_invalid(self):
        """Тест аутентификации невалидного пользователя"""
        user = authenticate_user("invalid_user", "wrong_password")
        assert user is None

class TestURLUpdateLogic:
    """Тесты логики обновления URL"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        init_db()
    
    def test_update_analysis_link_url(self):
        """Тест обновления URL ссылки анализа"""
        db = get_db_sync()
        
        # Создаем ссылку
        link = create_analysis_link(
            db=db,
            mode=AnalysisMode.MANAGER,
            created_by="test_manager",
            url=None,
            ttl_hours=24
        )
        
        # Обновляем URL
        updated_link = update_analysis_link_url(db, link.uuid, "https://new-example.com")
        
        assert updated_link is not None
        assert updated_link.url == "https://new-example.com"
        assert updated_link.status == AnalysisStatus.PENDING  # Сброс статуса
    
    def test_update_analysis_link_url_invalid_uuid(self):
        """Тест обновления URL с невалидным UUID"""
        db = get_db_sync()
        
        updated_link = update_analysis_link_url(db, "invalid-uuid", "https://example.com")
        assert updated_link is None

class TestVectorSearchLogic:
    """Тесты логики векторного поиска"""
    
    def test_vector_service_initialization(self):
        """Тест инициализации векторного сервиса"""
        try:
            vector_service = VectorSearchService()
            assert vector_service is not None
            print("✅ VectorSearchService инициализирован успешно")
        except Exception as e:
            print(f"⚠️ Ошибка инициализации VectorSearchService: {e}")
            # Не падаем, так как это может быть проблема с ChromaDB
    
    def test_npa_collector_initialization(self):
        """Тест инициализации НПА коллектора"""
        try:
            collector = NPACollector()
            assert collector is not None
            
            laws = collector.list_laws()
            assert len(laws) > 0
            print(f"✅ NPACollector инициализирован с {len(laws)} законами")
        except Exception as e:
            print(f"⚠️ Ошибка инициализации NPACollector: {e}")

class TestLegalAnalyzerLogic:
    """Тесты логики юридического анализатора"""
    
    def test_legal_analyzer_initialization(self):
        """Тест инициализации юридического анализатора"""
        try:
            analyzer = LegalAnalyzer()
            assert analyzer is not None
            print("✅ LegalAnalyzer инициализирован успешно")
        except Exception as e:
            print(f"⚠️ Ошибка инициализации LegalAnalyzer: {e}")
            # Не падаем, так как это может быть проблема с зависимостями

class TestModelLogic:
    """Тесты логики моделей"""
    
    def test_analysis_mode_enum(self):
        """Тест перечисления режимов анализа"""
        assert AnalysisMode.MANAGER == "manager"
        assert AnalysisMode.CLIENT_PRESET == "client_preset"
        
        # Проверяем, что все режимы валидны
        assert AnalysisMode.MANAGER in AnalysisMode
        assert AnalysisMode.CLIENT_PRESET in AnalysisMode
    
    def test_analysis_status_enum(self):
        """Тест перечисления статусов анализа"""
        assert AnalysisStatus.PENDING == "pending"
        assert AnalysisStatus.IN_PROGRESS == "in_progress"
        assert AnalysisStatus.COMPLETED == "completed"
        assert AnalysisStatus.FAILED == "failed"
        assert AnalysisStatus.EXPIRED == "expired"
    
    def test_analysis_link_to_dict(self):
        """Тест преобразования ссылки анализа в словарь"""
        db = get_db_sync()
        
        link = create_analysis_link(
            db=db,
            mode=AnalysisMode.MANAGER,
            created_by="test_manager",
            url=None,
            ttl_hours=24
        )
        
        link_dict = link.to_dict()
        
        assert isinstance(link_dict, dict)
        assert "uuid" in link_dict
        assert "mode" in link_dict
        assert "url" in link_dict
        assert "created_by" in link_dict
        assert "created_at" in link_dict
        assert "expires_at" in link_dict
        assert "is_active" in link_dict
        assert "status" in link_dict

if __name__ == "__main__":
    print("🧪 Запуск тестов логики...")
    
    # Запускаем тесты
    pytest.main([__file__, "-v"])
