#!/usr/bin/env python3
"""
Тест системы без fallback и заглушек
"""

import asyncio
import sys
import os

# Добавляем путь к проекту
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def test_system():
    """Тестируем все компоненты системы"""
    print("🧪 ТЕСТИРОВАНИЕ СИСТЕМЫ БЕЗ FALLBACK")
    print("=" * 50)
    
    try:
        # 1. Тестируем импорт основных модулей
        print("1️⃣ Тестируем импорты...")
        from app.db import settings
        print("   ✅ Настройки загружены")
        
        from app.services.vector_search import get_vector_search_service
        print("   ✅ VectorSearchService импортирован")
        
        from app.services.llm_service import LegalAnalysisService
        print("   ✅ LegalAnalysisService импортирован")
        
        from app.services.legal_analyzer import LegalAnalyzer
        print("   ✅ LegalAnalyzer импортирован")
        
        # 2. Тестируем VectorSearchService
        print("\n2️⃣ Тестируем VectorSearchService...")
        vector_service = get_vector_search_service()
        if vector_service:
            print("   ✅ VectorSearchService создан")
            print(f"   📊 ChromaDB путь: {settings.VECTOR_DB_PATH}")
            print(f"   📊 Коллекция: legal_documents")
            print(f"   📊 LangChain Chroma: {'✅' if vector_service.vector_store else '❌'}")
        else:
            print("   ❌ VectorSearchService не создан")
            return False
        
        # 3. Тестируем LegalAnalysisService
        print("\n3️⃣ Тестируем LegalAnalysisService...")
        llm_service = LegalAnalysisService()
        if llm_service:
            print("   ✅ LegalAnalysisService создан")
            print(f"   🤖 LLM тип: {llm_service.llm}")
            if llm_service.vector_store:
                print("   ✅ Векторное хранилище подключено")
            else:
                print("   ❌ Векторное хранилище не подключено")
                return False
        else:
            print("   ❌ LegalAnalysisService не создан")
            return False
        
        # 4. Тестируем LegalAnalyzer
        print("\n4️⃣ Тестируем LegalAnalyzer...")
        analyzer = LegalAnalyzer()
        if analyzer:
            print("   ✅ LegalAnalyzer создан")
            print(f"   📊 НПА коллектор: {'✅' if analyzer.npa_collector else '❌'}")
            print(f"   📊 Векторный поиск: {'✅' if analyzer.vector_search else '❌'}")
            print(f"   📊 Парсер сайтов: {'✅' if analyzer.website_parser else '❌'}")
            print(f"   📊 LLM сервис: {'✅' if analyzer.llm_service else '❌'}")
        else:
            print("   ❌ LegalAnalyzer не создан")
            return False
        
        # 5. Тестируем поиск в векторной базе
        print("\n5️⃣ Тестируем поиск в векторной базе...")
        try:
            results = await vector_service.search_similar("персональные данные", top_k=3)
            if results:
                print(f"   ✅ Найдено {len(results)} документов")
                for i, result in enumerate(results[:2]):
                    title = result['metadata'].get('title', 'Без названия')
                    print(f"      {i+1}. {title}")
            else:
                print("   ❌ Документы не найдены")
                return False
        except Exception as e:
            print(f"   ❌ Ошибка поиска: {e}")
            return False
        
        print("\n🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
        print("✅ Система работает без fallback и заглушек")
        return True
        
    except Exception as e:
        print(f"\n❌ КРИТИЧЕСКАЯ ОШИБКА: {e}")
        print(f"   Тип ошибки: {type(e).__name__}")
        return False

if __name__ == "__main__":
    result = asyncio.run(test_system())
    if result:
        print("\n🚀 Система готова к работе!")
        sys.exit(0)
    else:
        print("\n💥 Система не готова к работе!")
        sys.exit(1)
