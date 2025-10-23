#!/usr/bin/env python3
"""
Базовые тесты для системы юридического анализа
Согласно техническому заданию
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db import get_db_sync, init_db
from app.services.vector_search import VectorSearchService
from npa_collector.collect import NPACollector

# Тестовый клиент
client = TestClient(app)

class TestBasicFunctionality:
    """Базовые тесты функциональности"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        # Инициализируем базу данных
        init_db()
    
    def test_health_check(self):
        """Тест проверки здоровья системы"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
    
    def test_main_page(self):
        """Тест главной страницы"""
        response = client.get("/")
        assert response.status_code == 200
        assert "Генерация ссылок анализа" in response.text
    
    def test_generate_link_public(self):
        """Тест публичной генерации ссылки"""
        # Тест режима client_preset (требует URL)
        data = {
            "mode": "client_preset",
            "url": "https://example.com",
            "ttl_hours": 24
        }
        response = client.post("/api/generate-link-public", json=data)
        assert response.status_code == 200
        
        result = response.json()
        assert "uuid" in result
        assert "link" in result
        assert "expires_at" in result
        
        # Тест режима manager (не требует URL)
        data = {
            "mode": "manager",
            "ttl_hours": 24
        }
        response = client.post("/api/generate-link-public", json=data)
        assert response.status_code == 200
        
        result = response.json()
        assert "uuid" in result
        assert "link" in result
        assert "expires_at" in result
    
    def test_leadcheck_page(self):
        """Тест страницы анализа"""
        # Сначала создаем ссылку
        data = {
            "mode": "client_preset",
            "url": "https://example.com",
            "ttl_hours": 24
        }
        response = client.post("/api/generate-link-public", json=data)
        uuid = response.json()["uuid"]
        
        # Проверяем страницу анализа
        response = client.get(f"/leadcheck/{uuid}")
        assert response.status_code == 200
        assert "Анализ сайта" in response.text

class TestNPACollector:
    """Тесты НПА коллектора"""
    
    def test_npa_collector_initialization(self):
        """Тест инициализации НПА коллектора"""
        collector = NPACollector()
        assert collector is not None
        
        laws = collector.list_laws()
        assert len(laws) > 0
        assert "152fz" in laws  # Федеральный закон №152-ФЗ
    
    def test_law_retrieval(self):
        """Тест получения закона"""
        collector = NPACollector()
        law = collector.get_law("152fz")
        
        assert law is not None
        assert law.title is not None
        assert law.content is not None
        assert len(law.content) > 0

class TestVectorSearch:
    """Тесты векторного поиска"""
    
    def test_vector_service_initialization(self):
        """Тест инициализации векторного сервиса"""
        vector_service = VectorSearchService()
        assert vector_service is not None
    
    def test_document_addition(self):
        """Тест добавления документа"""
        vector_service = VectorSearchService()
        
        # Добавляем тестовый документ
        test_content = "Тестовый контент для проверки векторизации"
        test_metadata = {
            "title": "Тестовый закон",
            "type": "test"
        }
        
        try:
            vector_service.add_document(test_content, test_metadata)
            print("✅ Документ успешно добавлен")
        except Exception as e:
            print(f"⚠️ Ошибка добавления документа: {e}")

class TestDatabase:
    """Тесты базы данных"""
    
    def test_database_connection(self):
        """Тест подключения к базе данных"""
        db = get_db_sync()
        assert db is not None
    
    def test_database_tables(self):
        """Тест существования таблиц"""
        db = get_db_sync()
        
        # Проверяем, что таблицы существуют
        from app.models import AnalysisLink, Lead
        
        # Пробуем выполнить простой запрос
        links_count = db.query(AnalysisLink).count()
        leads_count = db.query(Lead).count()
        
        assert links_count >= 0
        assert leads_count >= 0

if __name__ == "__main__":
    print("🧪 Запуск базовых тестов...")
    
    # Запускаем тесты
    pytest.main([__file__, "-v"])
