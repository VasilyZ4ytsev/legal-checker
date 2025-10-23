#!/usr/bin/env python3
"""
Загрузка НПА в векторную базу ChromaDB
"""

import asyncio
import sys
import os

# Добавляем путь к проекту
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def load_npa_to_vector():
    """Загружаем НПА в векторную базу"""
    print("📚 ЗАГРУЗКА НПА В ВЕКТОРНУЮ БАЗУ")
    print("=" * 50)
    
    try:
        # Импортируем необходимые модули
        from app.services.vector_search import get_vector_search_service
        from npa_collector.collect import NPACollector
        
        # 1. Создаем VectorSearchService
        print("1️⃣ Инициализируем VectorSearchService...")
        vector_service = get_vector_search_service()
        print("   ✅ VectorSearchService готов")
        
        # 2. Создаем NPACollector
        print("\n2️⃣ Инициализируем NPACollector...")
        npa_collector = NPACollector()
        print("   ✅ NPACollector готов")
        
        # 3. Получаем НПА
        print("\n3️⃣ Загружаем НПА...")
        law_list = npa_collector.list_laws()
        print(f"   📊 Найдено {len(law_list)} НПА")
        
        # Получаем полные данные для каждого закона
        npa_documents = []
        for law_info in law_list:
            law_id = law_info['id']
            full_law = npa_collector.get_law(law_id)
            if full_law:
                npa_documents.append(full_law)
        
        # 4. Загружаем в векторную базу
        print("\n4️⃣ Загружаем в ChromaDB...")
        loaded_count = 0
        
        for i, doc in enumerate(npa_documents, 1):
            try:
                # Подготавливаем данные для ChromaDB
                doc_id = f"npa_{i}"
                content = doc.get('content', '')
                metadata = {
                    'title': doc.get('title', 'Без названия'),
                    'category': doc.get('category', 'Общие'),
                    'law': doc.get('law', ''),
                    'article': doc.get('article', ''),
                    'source': doc.get('source', '')
                }
                
                # Добавляем документ в ChromaDB
                await vector_service.add_document(
                    doc_id=doc_id,
                    content=content,
                    metadata=metadata
                )
                
                loaded_count += 1
                print(f"   ✅ Загружен {i}/{len(npa_documents)}: {metadata['title']}")
                
            except Exception as e:
                print(f"   ❌ Ошибка загрузки {i}: {e}")
        
        print(f"\n🎉 ЗАГРУЗКА ЗАВЕРШЕНА!")
        print(f"   📊 Загружено: {loaded_count}/{len(npa_documents)} НПА")
        
        # 5. Тестируем поиск
        print("\n5️⃣ Тестируем поиск...")
        results = await vector_service.search_similar("персональные данные", top_k=3)
        if results:
            print(f"   ✅ Найдено {len(results)} документов")
            for i, result in enumerate(results[:2]):
                title = result['metadata'].get('title', 'Без названия')
                print(f"      {i+1}. {title}")
        else:
            print("   ❌ Документы не найдены")
        
        return True
        
    except Exception as e:
        print(f"\n❌ КРИТИЧЕСКАЯ ОШИБКА: {e}")
        return False

if __name__ == "__main__":
    result = asyncio.run(load_npa_to_vector())
    if result:
        print("\n🚀 НПА успешно загружены в векторную базу!")
        sys.exit(0)
    else:
        print("\n💥 Ошибка загрузки НПА!")
        sys.exit(1)
