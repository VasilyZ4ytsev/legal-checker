#!/usr/bin/env python3
"""
Скрипт для построения векторного индекса НПА
Согласно техническому заданию
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.vector_search import VectorSearchService
from npa_collector.collect import NPACollector
from app.db import settings

def build_vector_index():
    """
    Построение векторного индекса для НПА
    """
    print("🔧 Построение векторного индекса НПА...")
    
    try:
        # Инициализируем сервисы
        print("📚 Инициализация НПА коллектора...")
        npa_collector = NPACollector()
        
        print("🔍 Инициализация векторного поиска...")
        vector_service = VectorSearchService()
        
        # Получаем список законов
        laws = npa_collector.list_laws()
        print(f"📋 Найдено {len(laws)} законов для обработки")
        
        # Обрабатываем каждый закон
        for law_info in laws:
            law_id = law_info["id"]  # Извлекаем ID из словаря
            print(f"📖 Обработка закона: {law_info}")
            
            try:
                # Получаем закон
                law = npa_collector.get_law(law_id)
                print(f"🔍 Получен закон: {law.get('title', 'NO TITLE') if law else 'NO LAW'}")
                print(f"🔍 Содержимое: {len(law.get('content', '')) if law else 0} символов")
                
                if law and law.get("content"):
                    # Добавляем в векторную базу (синхронный вызов асинхронного метода)
                    import asyncio
                    asyncio.run(vector_service.add_document(
                        doc_id=law_id,
                        content=law.get("content"),
                        metadata={
                            "law_id": law_id,
                            "title": law.get("title"),
                            "category": law.get("category"),
                            "type": "law",
                            "source": "npa_collector"
                        }
                    ))
                    print(f"✅ Закон {law_id} добавлен в индекс")
                else:
                    print(f"⚠️ Закон {law_id} не содержит контента")
                    
            except Exception as e:
                print(f"❌ Ошибка обработки закона {law_id}: {e}")
        
        print("🎉 Векторный индекс успешно построен!")
        
        # Проверяем количество документов
        collection = vector_service.get_collection()
        if collection:
            count = collection.count()
            print(f"📊 Всего документов в индексе: {count}")
        
    except Exception as e:
        print(f"❌ Ошибка построения индекса: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("Запуск построения векторного индекса НПА")
    print("=" * 50)
    
    success = build_vector_index()
    
    if success:
        print("✅ Индекс успешно построен!")
        sys.exit(0)
    else:
        print("❌ Ошибка построения индекса")
        sys.exit(1)
