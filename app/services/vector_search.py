"""
Сервис для семантического поиска по НПА через векторную базу
"""
import asyncio
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
from openai import OpenAI
# from langchain_core.documents import Document
import numpy as np
from app.db import settings
import json
import os
import httpx

class VectorSearchService:
    """Сервис для семантического поиска по НПА"""
    
    def __init__(self):
        self.client = None
        self.vector_store = None
        self.embeddings = None
        self.collection = None
        self._openai_client = None
        self._initialize()
    
    def _initialize(self):
        """Инициализация векторной базы"""
        try:
            # Локальный режим: отключаем внешние эмбеддинги, чтобы все работало в РФ
            self._openai_client = None
            
            # Создаем ChromaDB клиент
            self.client = chromadb.PersistentClient(
                path=settings.VECTOR_DB_PATH,
                settings=Settings(anonymized_telemetry=False)
            )
            print(f"✅ Создан ChromaDB клиент: {settings.VECTOR_DB_PATH}")
            
            # Создаем или получаем коллекцию без встроенной функции эмбеддингов
            # Будем создавать эмбеддинги вручную для совместимости
            self.collection = self.client.get_or_create_collection(
                name="legal_documents",
                metadata={"hnsw:space": "cosine"}
            )
            
            # Создаем заглушку для совместимости с LangChain
            self.embeddings = None
            
            print("✅ VectorSearchService инициализирован успешно")
            print(f"   Провайдер эмбеддингов: Local")
            print(f"   ChromaDB путь: {settings.VECTOR_DB_PATH}")
            print(f"   Коллекция: legal_documents")
            print(f"   LangChain Chroma: пропущено (используется прямой доступ к ChromaDB)")
            
        except Exception as e:
            print(f"❌ Критическая ошибка инициализации VectorSearchService: {e}")
            raise e
    
    def get_langchain_vectorstore(self):
        """Заглушка: LangChain VectorStore не используется"""
        return None
    
    def get_chromadb_client(self):
        """Получение ChromaDB клиента"""
        return self.client

    def get_collection(self):
        """Возвращает активную коллекцию ChromaDB"""
        if not self.collection:
            raise Exception("Коллекция не инициализирована")
        return self.collection
    
    async def search_similar(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """
        Семантический поиск похожих документов
        
        Args:
            query: Поисковый запрос
            top_k: Количество результатов
            
        Returns:
            Список найденных документов с метаданными
        """
        if not self.collection:
            raise Exception("Векторная база не инициализирована")
        
        try:
            # Получаем все документы и считаем простую текстовую схожесть
            all_docs = self.collection.get(include=["documents", "metadatas"]) or {}
            docs = all_docs.get("documents") or []
            metadatas = all_docs.get("metadatas") or []
            # ids не входит в include, поэтому берём из результата, если есть
            ids = all_docs.get("ids") or list(range(len(docs)))
            if not docs:
                return []
            def tokenize(t: str) -> set:
                import re
                return set(re.findall(r"[\w\-]+", (t or "").lower()))
            q = tokenize(query)
            scores = []
            for d in docs:
                tok = tokenize(d)
                inter = len(q & tok)
                union = len(q | tok) or 1
                scores.append(inter / union)
            ranked = sorted(range(len(docs)), key=lambda i: scores[i], reverse=True)[:top_k]
            out: List[Dict[str, Any]] = []
            for i in ranked:
                out.append({
                    'id': ids[i] if i < len(ids) else i,
                    'content': docs[i],
                    'metadata': metadatas[i] if i < len(metadatas) else {},
                    'relevance_score': float(scores[i]),
                    'source': (metadatas[i] or {}).get('source', 'unknown') if i < len(metadatas) else 'unknown'
                })
            return out
            
        except Exception as e:
            print(f"❌ Ошибка поиска: {e}")
            return []
    
    async def search_by_law_category(self, category: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Поиск документов по категории закона
        
        Args:
            category: Категория закона (например, "персональные данные", "реклама")
            top_k: Количество результатов
            
        Returns:
            Список найденных документов с метаданными
        """
        if not self.collection:
            raise Exception("Векторная база не инициализирована")
        
        try:
            # Нормализуем и маппим категории RU↔EN
            cat = (category or "").strip().lower()
            category_map = {
                # RU → EN buckets
                "персональные данные": ["privacy", "pd", "152fz"],
                "конфиденциальность": ["privacy", "pd"],
                "реклама": ["advertising", "ad"],
                "информация": ["information", "it", "149fz"],
                "платежи": ["payments", "kkt", "54fz"],
                "касса": ["payments", "kkt"],
                "электронная подпись": ["esign", "63fz"],
                "бухгалтерия": ["accounting", "402fz"],
                "потребители": ["consumer", "2300-1"],
                # EN → EN buckets
                "privacy": ["privacy"],
                "advertising": ["advertising"],
                "information": ["information"],
                "payments": ["payments", "kkt"],
                "accounting": ["accounting"],
                "consumer": ["consumer"],
                "esign": ["esign"],
            }

            mapped = category_map.get(cat, [cat] if cat else [])

            where_filter: Dict[str, Any]
            if len(mapped) == 1:
                where_filter = {"category": {"$eq": mapped[0]}}
            else:
                where_filter = {"category": {"$in": mapped}}

            # Получаем документы по where-фильтру без автогенерации эмбеддингов
            results = self.collection.get(
                where=where_filter,
                include=["documents", "metadatas"],
                limit=top_k
            )
            
            # Форматируем результаты
            formatted_results = []
            docs = results.get("documents") or []
            metadatas = results.get("metadatas") or []
            ids = results.get("ids") or []
            for i, doc in enumerate(docs):
                formatted_results.append({
                    "id": (ids[i] if i < len(ids) else None) or (metadatas[i].get("law_id") if i < len(metadatas) else None) or f"doc_{i}",
                    "content": doc,
                    "metadata": metadatas[i] if i < len(metadatas) else {},
                    # Для категорий релевантность условная, используем фиксированное значение
                    "relevance_score": 0.5
                })
            
            return formatted_results
            
        except Exception as e:
            print(f"❌ Ошибка поиска по категории {category}: {e}")
            # Fallback на обычный поиск
            return await self.search_similar(category, top_k)
    
    async def _create_embedding(self, text: str) -> List[float]:
        """Локальный псевдо-эмбеддинг: частотный словарь (для совместимости интерфейса)."""
        import re
        tokens = re.findall(r"[\w\-]+", (text or "").lower())
        # Преобразуем в простую векторизацию: частоты топ-100 токенов
        from collections import Counter
        counts = Counter(tokens)
        top = [w for w, _ in counts.most_common(100)]
        return [float(counts.get(w, 0)) for w in top]
    
    async def add_document(self, doc_id: str, content: str, metadata: Dict[str, Any]):
        """
        Добавление одного документа в векторную базу
        
        Args:
            doc_id: Уникальный идентификатор документа
            content: Содержимое документа
            metadata: Метаданные документа
        """
        try:
            if not self.collection:
                raise Exception("Коллекция не инициализирована")
            
            # Добавляем документ в ChromaDB без внешних эмбеддингов
            self.collection.add(
                documents=[content],
                metadatas=[metadata],
                ids=[doc_id]
            )
            
        except Exception as e:
            print(f"❌ Ошибка добавления документа {doc_id}: {e}")
            raise e
    
    async def add_documents(self, documents: List[Dict], collection_name: str = "legal_documents"):
        """
        Добавление документов в векторную базу
        
        Args:
            documents: Список документов LangChain
            collection_name: Имя коллекции
        """
        try:
            if not self.collection:
                raise Exception("Коллекция не инициализирована")

            # Подготовка данных
            contents = [doc.get("page_content", "") for doc in documents]
            metadatas = [doc.get("metadata", {}) for doc in documents]
            ids = [
                (doc.get("id") if isinstance(doc, dict) and doc.get("metadata") else None)
                or f"doc_{i}"
                for i, doc in enumerate(documents)
            ]

            # Добавление в коллекцию
            self.collection.add(
                documents=contents,
                metadatas=metadatas,
                ids=ids
            )
            print(f"✅ Добавлено {len(documents)} документов (через ChromaDB) в {collection_name}")
            
        except Exception as e:
            print(f"❌ Ошибка добавления документов: {e}")
            raise e
    
    async def similarity_search(self, query: str, k: int = 5) -> List[Dict]:
        """
        Семантический поиск через LangChain
        
        Args:
            query: Поисковый запрос
            k: Количество результатов
            
        Returns:
            Список найденных документов LangChain
        """
        try:
            if not self.collection:
                raise Exception("Коллекция не инициализирована")

            # Создаем эмбеддинг запроса и выполняем поиск напрямую в ChromaDB
            query_embedding = await self._create_embedding(query)
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=k,
                include=["documents", "metadatas", "distances"],
            )

            out: List[Dict] = []
            if results.get("documents") and results["documents"][0]:
                documents = results["documents"][0]
                metadatas = results.get("metadatas", [[{}]])[0]
                distances = results.get("distances", [[0.0]])[0]
                for i, content in enumerate(documents):
                    metadata = metadatas[i] if i < len(metadatas) else {}
                    distance = distances[i] if i < len(distances) else 0.0
                    relevance_score = max(0.0, min(1.0, 1.0 - float(distance)))
                    out.append({
                        "id": metadata.get("law_id") or f"doc_{i}",
                        "content": content,
                        "metadata": metadata,
                        "relevance_score": relevance_score,
                    })
            return out
            
        except Exception as e:
            print(f"❌ Ошибка similarity_search: {e}")
            return []
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Получение информации о коллекции"""
        try:
            if not self.collection:
                return {"error": "Коллекция не инициализирована"}
            
            count = self.collection.count()
            return {
                "name": "legal_documents",
                "document_count": count,
                "path": settings.VECTOR_DB_PATH,
                "status": "active"
            }
        except Exception as e:
            return {"error": str(e)}
    
    async def clear_collection(self, collection_name: str = "legal_documents"):
        """Очистка коллекции"""
        try:
            if self.client:
                self.client.delete_collection(collection_name)
                # Создаем новую коллекцию
                self.collection = self.client.create_collection(
                    name=collection_name,
                    metadata={"hnsw:space": "cosine"}
                )
                print(f"✅ Коллекция {collection_name} очищена")
        except Exception as e:
            print(f"❌ Ошибка очистки коллекции: {e}")
    
    def __del__(self):
        """Деструктор для корректного закрытия соединений"""
        try:
            if self.client:
                self.client.reset()
        except:
            pass

# Глобальный экземпляр сервиса
_vector_search_service = None

def get_vector_search_service() -> VectorSearchService:
    """Получение глобального экземпляра VectorSearchService"""
    global _vector_search_service
    if _vector_search_service is None:
        try:
            _vector_search_service = VectorSearchService()
            print("✅ VectorSearchService создан и готов к работе")
        except Exception as e:
            print(f"❌ Не удалось создать VectorSearchService: {e}")
            raise e
    return _vector_search_service
