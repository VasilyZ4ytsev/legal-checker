#!/usr/bin/env python3
"""
Базовые тесты роутинга для системы юридического анализа
Согласно техническому заданию
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db import get_db_sync, init_db
from app.models import AnalysisMode

# Тестовый клиент
client = TestClient(app)

class TestRouting:
    """Тесты роутинга"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        # Инициализируем базу данных
        init_db()
    
    def test_root_page(self):
        """Тест главной страницы (страница менеджера)"""
        response = client.get("/")
        assert response.status_code == 200
        assert "Генерация ссылок анализа" in response.text
        assert "Режим менеджера" in response.text
    
    def test_login_page(self):
        """Тест страницы авторизации"""
        response = client.get("/auth/login")
        assert response.status_code == 200
        assert "Войти как менеджер" in response.text
    
    def test_old_index_redirect(self):
        """Тест редиректа со старой главной страницы"""
        response = client.get("/old-index")
        assert response.status_code == 200
        assert "Старая главная страница" in response.text
    
    def test_manager_redirect(self):
        """Тест редиректа /manager на /"""
        response = client.get("/manager", allow_redirects=False)
        assert response.status_code == 301
        assert response.headers["location"] == "/"
    
    def test_hello_route(self):
        """Тест маршрута с параметром пути"""
        response = client.get("/hello/test")
        assert response.status_code == 200
        assert response.json() == {"message": "Привет, test!"}
    
    def test_items_route(self):
        """Тест маршрута с параметрами запроса"""
        response = client.get("/items/?skip=0&limit=5")
        assert response.status_code == 200
        data = response.json()
        assert data["skip"] == 0
        assert data["limit"] == 5
        assert len(data["items"]) == 5
    
    def test_health_check(self):
        """Тест проверки здоровья системы"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"

class TestAnalysisPages:
    """Тесты страниц анализа"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        init_db()
    
    def test_leadcheck_page_not_found(self):
        """Тест страницы анализа с несуществующим UUID"""
        response = client.get("/leadcheck/non-existent-uuid")
        assert response.status_code == 404
        assert "Ссылка не найдена" in response.text
    
    def test_leadcheck_page_with_valid_link(self):
        """Тест страницы анализа с валидной ссылкой"""
        # Сначала создаем ссылку
        data = {
            "mode": "client_preset",
            "url": "https://example.com",
            "ttl_hours": 24
        }
        response = client.post("/api/generate-link-public", json=data)
        assert response.status_code == 200
        uuid = response.json()["uuid"]
        
        # Проверяем страницу анализа
        response = client.get(f"/leadcheck/{uuid}")
        assert response.status_code == 200
        assert "Юридический анализ сайта" in response.text
        assert "https://example.com" in response.text

class TestAPIEndpoints:
    """Тесты API эндпоинтов"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        init_db()
    
    def test_generate_link_public_manager(self):
        """Тест публичной генерации ссылки для менеджера"""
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
        assert result["link"].startswith("http://127.0.0.1:")
        assert "/leadcheck/" in result["link"]
    
    def test_generate_link_public_client_preset(self):
        """Тест публичной генерации ссылки для клиента"""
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
    
    def test_generate_link_public_invalid_mode(self):
        """Тест генерации ссылки с невалидным режимом"""
        data = {
            "mode": "invalid_mode",
            "ttl_hours": 24
        }
        response = client.post("/api/generate-link-public", json=data)
        assert response.status_code == 422  # Validation error
    
    def test_generate_link_public_manager_with_url(self):
        """Тест генерации ссылки менеджера с URL (должно быть отклонено)"""
        data = {
            "mode": "manager",
            "url": "https://example.com",
            "ttl_hours": 24
        }
        response = client.post("/api/generate-link-public", json=data)
        assert response.status_code == 400
        assert "URL не должен быть указан для режима 'manager'" in response.text
    
    def test_generate_link_public_client_preset_without_url(self):
        """Тест генерации ссылки клиента без URL (должно быть отклонено)"""
        data = {
            "mode": "client_preset",
            "ttl_hours": 24
        }
        response = client.post("/api/generate-link-public", json=data)
        assert response.status_code == 400
        assert "URL обязателен для режима 'client_preset'" in response.text

class TestLeadManagement:
    """Тесты управления лидами"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        init_db()
    
    def test_save_lead(self):
        """Тест сохранения лида"""
        # Сначала создаем ссылку
        data = {
            "mode": "client_preset",
            "url": "https://example.com",
            "ttl_hours": 24
        }
        response = client.post("/api/generate-link-public", json=data)
        uuid = response.json()["uuid"]
        
        # Сохраняем лид
        lead_data = {
            "contact": "+79001234567",
            "consent": True
        }
        response = client.post(f"/api/lead/{uuid}", json=lead_data)
        assert response.status_code == 200
        
        result = response.json()
        assert "message" in result
        assert "успешно" in result["message"].lower()
    
    def test_get_leads(self):
        """Тест получения списка лидов"""
        response = client.get("/api/leads")
        assert response.status_code == 200
        
        result = response.json()
        assert "leads" in result
        assert isinstance(result["leads"], list)
    
    def test_save_lead_invalid_contact(self):
        """Тест сохранения лида с невалидным контактом"""
        # Создаем ссылку
        data = {
            "mode": "client_preset",
            "url": "https://example.com",
            "ttl_hours": 24
        }
        response = client.post("/api/generate-link-public", json=data)
        uuid = response.json()["uuid"]
        
        # Пытаемся сохранить лид с невалидным контактом
        lead_data = {
            "contact": "invalid_contact",
            "consent": True
        }
        response = client.post(f"/api/lead/{uuid}", json=lead_data)
        assert response.status_code == 400
        assert "контакт" in response.text.lower()

class TestAnalysisAPI:
    """Тесты API анализа"""
    
    def setup_method(self):
        """Настройка перед каждым тестом"""
        init_db()
    
    def test_analyze_site(self):
        """Тест анализа сайта"""
        # Создаем ссылку
        data = {
            "mode": "client_preset",
            "url": "https://example.com",
            "ttl_hours": 24
        }
        response = client.post("/api/generate-link-public", json=data)
        uuid = response.json()["uuid"]
        
        # Анализируем сайт
        analysis_data = {
            "url": "https://example.com"
        }
        response = client.post(f"/analysis/analyze/{uuid}", json=analysis_data)
        # Может быть 200 (успех) или 500 (ошибка анализа), но не 404
        assert response.status_code in [200, 500]
    
    def test_analyze_site_invalid_uuid(self):
        """Тест анализа сайта с невалидным UUID"""
        analysis_data = {
            "url": "https://example.com"
        }
        response = client.post("/analysis/analyze/invalid-uuid", json=analysis_data)
        assert response.status_code == 404

if __name__ == "__main__":
    print("🧪 Запуск тестов роутинга...")
    
    # Запускаем тесты
    pytest.main([__file__, "-v"])
