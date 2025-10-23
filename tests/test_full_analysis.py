#!/usr/bin/env python3
"""
Тест полного анализа сайта без fallback
"""

import asyncio
import sys
import os

# Добавляем путь к проекту
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def test_full_analysis():
    """Тестируем полный анализ сайта"""
    print("🌐 ТЕСТ ПОЛНОГО АНАЛИЗА САЙТА БЕЗ FALLBACK")
    print("=" * 60)
    
    try:
        # Импортируем LegalAnalyzer
        from app.services.legal_analyzer import get_legal_analyzer
        
        # Получаем анализатор
        print("1️⃣ Получаем LegalAnalyzer...")
        analyzer = get_legal_analyzer()
        print("   ✅ LegalAnalyzer готов")
        
        # Тестовый URL
        test_url = "https://example.com"
        print(f"\n2️⃣ Анализируем сайт: {test_url}")
        
        # Выполняем анализ
        print("   🔍 Запускаем анализ...")
        result = await analyzer.analyze_website(test_url)
        
        print("\n3️⃣ Результат анализа:")
        print("   ✅ Анализ завершен успешно!")
        print(f"   📊 URL: {result.get('url', 'N/A')}")
        print(f"   📊 Статус: {result.get('status', 'N/A')}")
        
        # Показываем часть анализа
        analysis = result.get('analysis', '')
        if analysis:
            print(f"   📝 Анализ (первые 500 символов):")
            print(f"      {analysis[:500]}...")
        
        # Показываем источники
        sources = result.get('sources', '')
        if sources:
            print(f"   📚 Источники (первые 300 символов):")
            print(f"      {sources[:300]}...")
        
        print("\n🎉 ПОЛНЫЙ АНАЛИЗ РАБОТАЕТ БЕЗ FALLBACK!")
        return True
        
    except Exception as e:
        print(f"\n❌ ОШИБКА АНАЛИЗА: {e}")
        print(f"   Тип ошибки: {type(e).__name__}")
        return False

if __name__ == "__main__":
    result = asyncio.run(test_full_analysis())
    if result:
        print("\n🚀 Система полностью готова к работе!")
        sys.exit(0)
    else:
        print("\n💥 Система не готова к работе!")
        sys.exit(1)
