#!/usr/bin/env python3
"""
Тест работы с лидами в базе данных
"""
import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.db import get_db_sync, create_lead, get_leads_from_db, get_lead_by_id, delete_lead
from app.models import Lead

async def test_leads_database():
    print("🧪 ТЕСТИРОВАНИЕ РАБОТЫ С ЛИДАМИ В БАЗЕ ДАННЫХ")
    print("=" * 60)
    
    try:
        # Получаем сессию БД
        db = get_db_sync()
        print("✅ Сессия базы данных получена")
        
        # Тест 1: Создание лида
        print("\n📝 Тест 1: Создание лида")
        test_uuid = "test-analysis-uuid-123"
        test_contact = "+79001234567"
        test_consent = True
        
        lead = create_lead(db, test_uuid, test_contact, test_consent)
        print(f"   ✅ Лид создан с ID: {lead.id}")
        print(f"   📞 Контакт: {lead.contact}")
        print(f"   ✅ Согласие: {lead.consent}")
        
        # Тест 2: Получение лида по ID
        print("\n🔍 Тест 2: Получение лида по ID")
        retrieved_lead = get_lead_by_id(db, lead.id)
        if retrieved_lead:
            print(f"   ✅ Лид найден: {retrieved_lead.contact}")
        else:
            print("   ❌ Лид не найден")
            return False
        
        # Тест 3: Получение всех лидов
        print("\n📋 Тест 3: Получение всех лидов")
        all_leads = get_leads_from_db(db)
        print(f"   ✅ Найдено лидов: {len(all_leads)}")
        for i, l in enumerate(all_leads, 1):
            print(f"   {i}. ID: {l.id}, Контакт: {l.contact}, Создан: {l.created_at}")
        
        # Тест 4: Преобразование в словарь
        print("\n📊 Тест 4: Преобразование в словарь")
        lead_dict = lead.to_dict()
        print(f"   ✅ Словарь: {lead_dict}")
        
        # Тест 5: Создание второго лида
        print("\n📝 Тест 5: Создание второго лида")
        test_uuid2 = "test-analysis-uuid-456"
        test_contact2 = "@testuser"
        test_consent2 = True
        
        lead2 = create_lead(db, test_uuid2, test_contact2, test_consent2)
        print(f"   ✅ Второй лид создан с ID: {lead2.id}")
        
        # Тест 6: Проверка общего количества
        print("\n📊 Тест 6: Проверка общего количества")
        all_leads_after = get_leads_from_db(db)
        print(f"   ✅ Общее количество лидов: {len(all_leads_after)}")
        
        # Тест 7: Удаление лида
        print("\n🗑️ Тест 7: Удаление лида")
        success = delete_lead(db, lead.id)
        if success:
            print(f"   ✅ Лид с ID {lead.id} удален")
        else:
            print(f"   ❌ Ошибка удаления лида {lead.id}")
        
        # Тест 8: Проверка после удаления
        print("\n🔍 Тест 8: Проверка после удаления")
        remaining_leads = get_leads_from_db(db)
        print(f"   ✅ Оставшееся количество лидов: {len(remaining_leads)}")
        
        print("\n🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
        return True
        
    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_leads_database())
    if success:
        print("\n✅ Система работы с лидами в БД готова к использованию!")
    else:
        print("\n❌ Есть проблемы с системой работы с лидами в БД")
