#!/usr/bin/env python3
"""
Тестовый скрипт для проверки интеграции всех компонентов MVP
"""

import requests
import json
import time

# Настройки
BASE_URL = "http://127.0.0.1:8003"
API_BASE = f"{BASE_URL}/api"

def test_health_check():
    """Тест проверки здоровья API"""
    print("🔍 Тест 1: Проверка здоровья API")
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            print("✅ API работает корректно")
            return True
        else:
            print(f"❌ API недоступен: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Ошибка подключения к API: {e}")
        return False

def test_generate_link():
    """Тест генерации ссылки"""
    print("\n🔗 Тест 2: Генерация ссылки")
    try:
        data = {
            "url": "https://example.com",
            "mode": "manager",
            "ttl_hours": 24
        }
        
        response = requests.post(f"{API_BASE}/generate-link-public", json=data)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Ссылка создана: {result['link']}")
            print(f"   UUID: {result['uuid']}")
            return result['uuid']
        else:
            print(f"❌ Ошибка создания ссылки: {response.status_code}")
            print(f"   Ответ: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return None

def test_lead_submission(uuid):
    """Тест отправки лида"""
    print(f"\n📝 Тест 3: Отправка лида для UUID: {uuid}")
    try:
        data = {
            "contact": "@testuser",
            "consent": True
        }
        
        response = requests.post(f"{API_BASE}/lead/{uuid}", json=data)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Лид сохранен: {result['message']}")
            print(f"   ID лида: {result['lead_id']}")
            return True
        else:
            print(f"❌ Ошибка сохранения лида: {response.status_code}")
            print(f"   Ответ: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

def test_get_leads():
    """Тест получения списка лидов"""
    print("\n📊 Тест 4: Получение списка лидов")
    try:
        response = requests.get(f"{API_BASE}/leads")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Лиды получены: {result['total']} записей")
            for lead in result['leads']:
                print(f"   - {lead['contact']} (UUID: {lead['uuid']})")
            return True
        else:
            print(f"❌ Ошибка получения лидов: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

def test_leadcheck_page(uuid):
    """Тест страницы leadcheck"""
    print(f"\n🌐 Тест 5: Страница leadcheck для UUID: {uuid}")
    try:
        response = requests.get(f"{BASE_URL}/leadcheck/{uuid}")
        
        if response.status_code == 200:
            print("✅ Страница leadcheck доступна")
            if "Юридический анализ сайта" in response.text:
                print("✅ HTML контент корректный")
                return True
            else:
                print("❌ HTML контент некорректный")
                return False
        else:
            print(f"❌ Страница недоступна: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

def main():
    """Основная функция тестирования"""
    print("🧪 Тестирование интеграции MVP Legal Checker")
    print("=" * 50)
    
    # Проверяем, что сервер запущен
    if not test_health_check():
        print("\n❌ Сервер не запущен. Запустите: uvicorn main:app --host 127.0.0.1 --port 8003 --reload")
        return
    
    # Тестируем генерацию ссылки
    uuid = test_generate_link()
    if not uuid:
        print("\n❌ Не удалось создать ссылку")
        return
    
    # Тестируем страницу leadcheck
    test_leadcheck_page(uuid)
    
    # Тестируем отправку лида
    if test_lead_submission(uuid):
        # Тестируем получение лидов
        test_get_leads()
    
    print("\n" + "=" * 50)
    print("🎯 Тестирование завершено!")
    print(f"📋 Для полного тестирования откройте: {BASE_URL}/leadcheck/{uuid}")

if __name__ == "__main__":
    main()

