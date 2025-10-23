"""
Сервис для юридического анализа сайтов через RAG
"""
import asyncio
from typing import List, Dict, Any, Optional
from pathlib import Path
import sys

# Добавляем пути для импорта
sys.path.append(str(Path(__file__).parent.parent.parent))

try:
    from npa_collector.collect import NPACollector
    from app.services.vector_search import get_vector_search_service
    from app.services.website_parser import website_parser
    from app.services.llm_service import LegalAnalysisService
    from app.db import settings
    print("✅ Все модули импортированы успешно")
except ImportError as e:
    print(f"⚠️ Ошибка импорта: {e}")
    NPACollector = None
    get_vector_search_service = None
    website_parser = None
    LegalAnalysisService = None
    settings = None
    

class LegalAnalyzer:
    """Основной класс для юридического анализа"""
    
    def __init__(self):
        print("🔧 Инициализация LegalAnalyzer...")
        
        # Проверяем доступность всех сервисов
        if NPACollector is None:
            raise Exception("NPACollector недоступен - критическая ошибка")
        if get_vector_search_service is None:
            raise Exception("VectorSearchService недоступен - критическая ошибка")
        if website_parser is None:
            raise Exception("WebsiteParser недоступен - критическая ошибка")
        if LegalAnalysisService is None:
            raise Exception("LegalAnalysisService недоступен - критическая ошибка")
        
        # Инициализируем НПА коллектор
        self.npa_collector = NPACollector()
        print("✅ NPACollector инициализирован")
        
        # Инициализируем векторный поиск
        from app.services.vector_search import VectorSearchService
        self.vector_search = VectorSearchService()
        print("✅ VectorSearchService инициализирован")
        
        # Инициализируем парсер сайтов
        self.website_parser = website_parser
        print("✅ WebsiteParser инициализирован")
        
        # Инициализируем LLM сервис
        self.llm_service = LegalAnalysisService()
        print("✅ LegalAnalysisService инициализирован")
        
        # Проверяем тип LLM
        if hasattr(self.llm_service, 'llm'):
            llm_type = self.llm_service.llm
            print(f"🔍 Тип LLM: {llm_type}")
            
            if llm_type == "gigachat":
                print("✅ GigaChat LLM доступен")
            elif llm_type == "mock":
                raise Exception("Заглушка LLM не поддерживается - требуется реальный LLM")
            else:
                print(f"🔍 Неизвестный тип LLM: {llm_type}")
        
        print(f"🔧 LegalAnalyzer готов. Все сервисы доступны:")
        print(f"   - НПА коллектор: ✅")
        print(f"   - Векторный поиск: ✅")
        print(f"   - Парсер сайтов: ✅")
        print(f"   - LLM сервис: ✅")
        
    async def analyze_website(self, url: str) -> Dict[str, Any]:
        """
        Основной метод анализа сайта
        """
        try:
            print(f"🔍 Начинаем анализ сайта: {url}")
            
            # Сохраняем URL для анализа
            self._last_analyzed_url = url
            
            # 1. Парсим сайт через реальный парсер
            website_content = await self._parse_website(url)
            
            # 2. Ищем релевантные НПА
            relevant_laws = await self._find_relevant_laws(website_content)
            
            # 3. Анализируем через LLM
            analysis_result = await self._analyze_with_llm(website_content, relevant_laws)
            
            # 4. Добавляем URL к результату
            analysis_result["url"] = url
            
            # 5. Форматируем результат
            formatted_result = self._format_analysis_result(analysis_result, relevant_laws)
            
            print(f"✅ Анализ завершен для {url}")
            return formatted_result
            
        except Exception as e:
            print(f"❌ Ошибка анализа: {e}")
            raise Exception(f"Анализ не удался: {e}")
    
    async def _parse_website(self, url: str) -> str:
        """
        Парсинг содержимого сайта через реальный парсер
        """
        if self.website_parser is None:
            raise Exception("Парсер сайтов недоступен")
        
        try:
            async with self.website_parser as parser:
                website_analysis = await parser.parse_website(url)
                
                # Формируем структурированный текст для анализа
                content_parts = []
                content_parts.append(f"САЙТ: {url}")
                content_parts.append(f"ЗАГОЛОВОК: {website_analysis.get('title', 'Без заголовка')}")
                content_parts.append("")
                
                # Основной контент
                if website_analysis.get('main_content'):
                    content_parts.append("ОСНОВНОЕ СОДЕРЖИМОЕ:")
                    content_parts.append(website_analysis['main_content'][:1000])
                    content_parts.append("")
                
                # Формы
                forms = website_analysis.get('forms', [])
                if forms:
                    content_parts.append("НАЙДЕННЫЕ ФОРМЫ:")
                    for i, form in enumerate(forms, 1):
                        content_parts.append(f"  {i}. Метод: {form.get('method', 'GET')}")
                        content_parts.append(f"     Действие: {form.get('action', 'Не указано')}")
                        fields = form.get('fields', [])
                        if fields:
                            content_parts.append(f"     Поля: {', '.join([f['name'] for f in fields])}")
                    content_parts.append("")
                
                # Политики
                policies = website_analysis.get('policies', {})
                if policies.get('found'):
                    content_parts.append("ПОЛИТИКИ:")
                    if policies.get('privacy_policy'):
                        content_parts.append(f"  - Политика конфиденциальности: {policies['privacy_policy']}")
                    if policies.get('terms_of_service'):
                        content_parts.append(f"  - Условия использования: {policies['terms_of_service']}")
                    if policies.get('cookie_policy'):
                        content_parts.append(f"  - Политика cookies: {policies['cookie_policy']}")
                else:
                    content_parts.append("ПОЛИТИКИ: Не найдены")
                content_parts.append("")
                
                # Cookies
                cookies = website_analysis.get('cookies_info', {})
                if cookies.get('banner_found'):
                    content_parts.append("COOKIES: Баннер найден")
                else:
                    content_parts.append("COOKIES: Баннер не найден")
                content_parts.append("")
                
                # Контактная информация
                contact = website_analysis.get('contact_info', {})
                if contact.get('company_name'):
                    content_parts.append(f"КОМПАНИЯ: {contact['company_name']}")
                if contact.get('phone'):
                    content_parts.append(f"ТЕЛЕФОНЫ: {', '.join(contact['phone'])}")
                if contact.get('email'):
                    content_parts.append(f"EMAIL: {', '.join(contact['email'])}")
                content_parts.append("")
                
                # Реклама
                advertising = website_analysis.get('advertising', {})
                if advertising.get('ads_found'):
                    content_parts.append("РЕКЛАМА: Найдена")
                    if advertising.get('age_restrictions'):
                        content_parts.append("  - Возрастные ограничения указаны")
                    else:
                        content_parts.append("  - Возрастные ограничения не указаны")
                else:
                    content_parts.append("РЕКЛАМА: Не найдена")
                content_parts.append("")
                
                # Сбор данных
                data_collection = website_analysis.get('data_collection', {})
                if data_collection.get('personal_data_collection'):
                    content_parts.append("СБОР ПЕРСОНАЛЬНЫХ ДАННЫХ: Обнаружен")
                    if data_collection.get('consent_required'):
                        content_parts.append("  - Требуется согласие")
                    else:
                        content_parts.append("  - Согласие не требуется")
                else:
                    content_parts.append("СБОР ПЕРСОНАЛЬНЫХ ДАННЫХ: Не обнаружен")
                content_parts.append("")
                
                # Выявленные проблемы
                legal_issues = website_analysis.get('legal_issues', [])
                if legal_issues:
                    content_parts.append("ВЫЯВЛЕННЫЕ ПРОБЛЕМЫ:")
                    for issue in legal_issues:
                        content_parts.append(f"  - {issue}")
                else:
                    content_parts.append("ВЫЯВЛЕННЫЕ ПРОБЛЕМЫ: Не найдены")
                
                return "\n".join(content_parts)
                
        except Exception as e:
            print(f"❌ Ошибка парсинга сайта {url}: {e}")
            raise e
    

    
    async def _find_relevant_laws(self, website_content: str) -> List[Dict[str, Any]]:
        """
        Семантический поиск релевантных НПА через векторную базу
        """
        if self.vector_search is None:
            raise Exception("Векторный поиск недоступен")
            
        try:
            print("🔍 Выполняем семантический поиск по НПА...")
            
            # 1. Сначала ищем по ключевым словам для определения категорий
            keywords = self._extract_keywords(website_content)
            print(f"🔑 Извлечены ключевые слова: {keywords}")
            
            # 2. Ищем документы по категориям
            category_results = []
            for keyword in keywords[:3]:  # Берем топ-3 ключевых слова
                results = await self.vector_search.search_by_law_category(keyword, top_k=3)
                category_results.extend(results)
            
            # 3. Выполняем семантический поиск по всему контенту
            semantic_results = await self.vector_search.search_similar(website_content, top_k=8)
            
            # 4. Объединяем и ранжируем результаты
            all_results = category_results + semantic_results
            
            # Убираем дубликаты по ID
            unique_results = {}
            for result in all_results:
                result_id = result.get("id", "")
                if result_id not in unique_results or result["relevance_score"] > unique_results[result_id]["relevance_score"]:
                    unique_results[result_id] = result
            
            # Сортируем по релевантности
            relevant_laws = sorted(
                unique_results.values(), 
                key=lambda x: x["relevance_score"], 
                reverse=True
            )
            
            # Возвращаем топ-5 результатов
            top_results = relevant_laws[:5]
            
            print(f"✅ Найдено {len(top_results)} релевантных НПА:")
            for i, law in enumerate(top_results):
                print(f"   {i+1}. {law['metadata'].get('title', 'Без названия')} (релевантность: {law['relevance_score']:.2f})")
            
            return top_results
            
        except Exception as e:
            print(f"❌ Ошибка семантического поиска: {e}")
            raise e
    
    def _extract_keywords(self, content: str) -> List[str]:
        """
        Извлечение ключевых слов из контента сайта
        """
        content_lower = content.lower()
        keywords = []
        
        # Ключевые слова для разных категорий законов
        keyword_categories = {
            "персональные данные": ["персональные данные", "пдн", "конфиденциальность", "согласие", "обработка данных"],
            "реклама": ["реклама", "рекламный", "баннер", "маркетинг", "продвижение"],
            "информация": ["информация", "сайт", "интернет", "данные", "контент"],
            "здоровье": ["здоровье", "медицина", "лечение", "врач", "клиника", "больница"],
            "лекарства": ["лекарство", "препарат", "медикамент", "аптека", "фармацевтика"],
            "финансы": ["деньги", "платеж", "банк", "кредит", "финанс", "расчет"]
        }
        
        # Проверяем каждую категорию
        for category, category_keywords in keyword_categories.items():
            for keyword in category_keywords:
                if keyword in content_lower:
                    keywords.append(category)
                    break  # Добавляем категорию только один раз
        
        # Если ключевые слова не найдены, это критическая ошибка
        if not keywords:
            raise Exception("Не удалось извлечь ключевые слова из контента сайта")
        
        return keywords
    

    
    async def _analyze_with_llm(self, website_content: str, relevant_laws: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Анализ через LLM с использованием найденных НПА
        """
        if self.llm_service is None:
            raise Exception("LLM сервис недоступен. Требуется реальный LLM.")
            
        try:
            # Проверяем тип LLM
            llm_type = getattr(self.llm_service, 'llm', None)
            print(f"🔍 Проверяем LLM тип: {llm_type}")
            
            if llm_type == "mock":
                raise Exception("Заглушка LLM не поддерживается. Требуется реальный LLM.")
            
            if llm_type != "gigachat":
                raise Exception(f"Неподдерживаемый тип LLM: {llm_type}. Ожидается GigaChat.")
            
            # Формируем контекст для LLM
            context = self._prepare_context(website_content, relevant_laws)
            
            # Создаем промпт для анализа
            prompt = self._create_analysis_prompt(website_content, context)
            
            print(f"🤖 Отправляем запрос в реальный LLM ({llm_type})...")
            
            # Анализируем через LLM
            response = await self.llm_service.analyze_legal_compliance(prompt)
            print("✅ Получен ответ от LLM")
            return self._parse_llm_response(response)
                
        except Exception as e:
            print(f"❌ Ошибка LLM анализа: {e}")
            raise Exception(f"LLM анализ не удался: {e}")
    
    def _prepare_context(self, website_content: str, relevant_laws: List[Dict[str, Any]]) -> str:
        """
        Подготовка структурированного контекста для LLM
        """
        if not relevant_laws:
            raise Exception("Релевантные НПА не найдены - требуется инициализация векторной базы")
        
        context_parts = []
        context_parts.append("=== РЕЛЕВАНТНЫЕ НОРМАТИВНЫЕ АКТЫ ===\n")
        
        for i, law in enumerate(relevant_laws, 1):
            # Получаем метаданные
            title = law['metadata'].get('title', 'Неизвестный документ')
            category = law['metadata'].get('category', 'Общие')
            article = law['metadata'].get('article', '')
            law_name = law['metadata'].get('law', '')
            
            # Формируем заголовок
            header = f"{i}. {title}"
            if article:
                header += f" (статья {article})"
            if law_name:
                header += f" - {law_name}"
            
            context_parts.append(header)
            context_parts.append(f"Категория: {category}")
            context_parts.append(f"Релевантность: {law['relevance_score']:.2f}")
            
            # Добавляем содержание (ограничиваем длину)
            content = law['content']
            if len(content) > 800:
                content = content[:800] + "..."
            
            context_parts.append(f"Содержание:\n{content}")
            context_parts.append("-" * 50)
        
        # Добавляем общие рекомендации по анализу
        context_parts.append("\n=== ИНСТРУКЦИИ ПО АНАЛИЗУ ===")
        context_parts.append("1. Проанализируй сайт на соответствие найденным НПА")
        context_parts.append("2. Укажи конкретные нарушения с ссылками на статьи")
        context_parts.append("3. Предложи конкретные меры по устранению нарушений")
        context_parts.append("4. Оцени общий уровень соответствия (0-100%)")
        
        return "\n".join(context_parts)
    
    def _create_analysis_prompt(self, website_content: str, context: str) -> str:
        """
        Создание структурированного промпта для LLM
        """
        return f"""
        Ты - эксперт по юридическому анализу сайтов с 15-летним опытом работы в области IT-права и защиты персональных данных.
        
        ЗАДАЧА: Проведи детальный юридический анализ сайта на предмет соответствия российскому законодательству.
        
        СОДЕРЖИМОЕ САЙТА ДЛЯ АНАЛИЗА:
        {website_content}
        
        {context}
        
        ТРЕБОВАНИЯ К АНАЛИЗУ:
        
        1. СТРУКТУРИРОВАННЫЙ АНАЛИЗ:
           - Опиши общую характеристику сайта
           - Определи основные направления деятельности
           - Выяви потенциальные области риска
        
        2. АНАЛИЗ СООТВЕТСТВИЯ НПА:
           - Для каждого найденного нарушения укажи:
             * Конкретную статью закона
             * Описание нарушения
             * Уровень риска (низкий/средний/высокий)
             * Возможные санкции
        
        3. РЕКОМЕНДАЦИИ:
           - Конкретные шаги по устранению нарушений
           - Приоритетность исправлений
           - Примеры корректного оформления
        
        4. ОБЩАЯ ОЦЕНКА:
           - Процент соответствия (0-100%)
           - Общий уровень риска
           - Время на исправление критических нарушений
        
        ФОРМАТ ОТВЕТА:
        Используй JSON структуру с полями: summary, violations, recommendations, compliance_score, risk_level, estimated_fix_time
        
        Будь максимально конкретным и практичным в рекомендациях.
        1. Соответствие ФЗ-152 "О персональных данных"
        2. Соответствие ФЗ-38 "О рекламе"
        3. Соответствие ФЗ-149 "Об информации, информационных технологиях и защите информации"
        4. Другие выявленные нарушения
        
        Для каждого нарушения укажи:
        - Название нарушения
        - Описание проблемы
        - Ссылку на статью закона
        - Уровень критичности (высокий/средний/низкий)
        
        Для каждой рекомендации укажи:
        - Название рекомендации
        - Описание действий
        - Приоритет (критический/высокий/средний)
        
        Ответь в формате JSON:
        {{
            "violations": [
                {{
                    "title": "Название нарушения",
                    "description": "Описание",
                    "law_reference": "Статья закона",
                    "severity": "Уровень критичности"
                }}
            ],
            "recommendations": [
                {{
                    "title": "Название рекомендации",
                    "description": "Описание",
                    "priority": "Приоритет"
                }}
            ],
            "summary": "Краткое резюме анализа",
            "compliance_score": 85
        }}
        """
    
    def _parse_llm_response(self, response: str) -> Dict[str, Any]:
        """
        Парсинг ответа LLM
        """
        try:
            import json
            # Пытаемся извлечь JSON из ответа
            if '{' in response and '}' in response:
                start = response.find('{')
                end = response.rfind('}') + 1
                json_str = response[start:end]
                parsed = json.loads(json_str)
                print("✅ JSON ответ LLM успешно распарсен")
                return parsed
            else:
                raise ValueError("JSON не найден в ответе")
        except Exception as e:
            print(f"❌ Ошибка парсинга ответа LLM: {e}")
            print(f"📝 Ответ LLM: {response[:200]}...")
            raise Exception(f"Не удалось распарсить ответ LLM: {e}")
    

    
    def _format_analysis_result(self, analysis_result: Dict[str, Any], relevant_laws: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Форматирование результата анализа
        """
        # Добавляем источники
        sources = []
        for law in relevant_laws:
            sources.append({
                "title": law["metadata"].get("title", "Неизвестно"),
                "description": f"Релевантность: {law['relevance_score']:.2f}",
                "category": law["metadata"].get("category", "Общие")
            })
        
        # URL должен быть передан в analysis_result
        url = analysis_result.get("url")
        if not url:
            raise Exception("URL не найден в результате анализа")
            
        return {
            "uuid": analysis_result.get("uuid"),
            "url": url,
            "status": "completed",
            "violations": analysis_result.get("violations", []),
            "recommendations": analysis_result.get("recommendations", []),
            "sources": sources,
            "summary": analysis_result.get("summary", ""),
            "compliance_score": analysis_result.get("compliance_score", 0)
        }
    
    def build_vector_index_from_npa(self):
        """
        Построение векторного индекса из НПА коллектора
        """
        if not hasattr(self, 'vector_builder') or self.vector_builder is None:
            raise Exception("VectorBuilder недоступен - критическая ошибка")
            
        try:
            print("🔨 Начинаем построение векторного индекса...")
            
            # Получаем все НПА
            laws = self.npa_collector.list_laws()
            
            if not laws:
                raise Exception("НПА не найдены в коллекторе - критическая ошибка")
            
            # Подготавливаем документы для индекса
            documents = []
            for law in laws:
                law_data = self.npa_collector.get_law(law["id"])
                if not law_data or not law_data.get("content"):
                    raise Exception(f"НПА {law['id']} не содержит контента - критическая ошибка")
                    
                documents.append({
                    "id": law["id"],
                    "content": law_data["content"],
                    "metadata": {
                        "title": law_data.get("title", ""),
                        "category": law_data.get("category", ""),
                        "tags": law_data.get("tags", []),
                        "source": "npa_collector"
                    }
                })
            
            # Пересобираем индекс
            self.vector_builder.rebuild_index(documents)
            
            print(f"✅ Векторный индекс построен, добавлено {len(documents)} документов")
            
        except Exception as e:
            print(f"❌ Ошибка построения индекса: {e}")
            raise e
    


# Создаем глобальный экземпляр
legal_analyzer = LegalAnalyzer()

def get_legal_analyzer():
    """Получение экземпляра LegalAnalyzer"""
    return legal_analyzer
