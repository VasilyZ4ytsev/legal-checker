from typing import List, Dict, Any
import requests
import json
# from langchain_community.vectorstores import Chroma
# from langchain_core.documents import Document
# from langchain_core.prompts import ChatPromptTemplate
# from langchain_core.runnables import RunnablePassthrough
# from langchain_core.output_parsers import StrOutputParser
from app.db import settings

class LegalAnalysisService:
    """Сервис для юридического анализа через LLM"""
    
    def __init__(self):
        self.vector_store = None
        self.llm = None
        self.chain = None
        try:
            self._initialize_llm()
            self._initialize_vector_store()
            self._create_chain()
        except Exception as e:
            print(f"❌ Критическая ошибка инициализации LLM сервиса: {e}")
            raise e
    
    def _initialize_llm(self):
        """Инициализация языковой модели"""
        try:
            # Оставляем только GigaChat как провайдера LLM
            if settings.DEFAULT_LLM_PROVIDER == "gigachat" and getattr(settings, "GIGACHAT_AUTH_KEY", None):
                self._initialize_gigachat()
            else:
                raise Exception("GigaChat не настроен. Укажите GIGACHAT_AUTH_KEY и DEFAULT_LLM_PROVIDER=gigachat в .env")
            
        except Exception as e:
            print(f"❌ Ошибка при инициализации LLM: {str(e)}")
            raise e
    
    def _initialize_yandex(self, api_key: str, folder_id: str):
        """Инициализация YandexGPT (совместим с OpenAI API)"""
        if not api_key or not folder_id:
            raise Exception("YandexGPT API ключ или Folder ID не найден")

        import os
        self.yandex_api_key = api_key
        self.yandex_folder_id = folder_id
        base = os.getenv("YANDEX_API_BASE") or getattr(settings, "YANDEX_API_BASE", "https://llm.api.cloud.yandex.net/foundationModels/v1")
        # Используем совместимый с OpenAI URL
        self.yandex_url = f"{base}/completion"
        self.llm = "yandex"
        
        print(f"🔧 Создаем YandexGPT клиент с параметрами:")
        print(f"   API Key: {self.yandex_api_key[:10]}...")
        print(f"   Folder ID: {self.yandex_folder_id}")
        print("✅ YandexGPT инициализирован успешно")

    def _gigachat_get_token(self) -> str:
        """Получение OAuth токена для GigaChat"""
        if self.gigachat_token:
            return self.gigachat_token
        # Санитизируем ключ (убираем кавычки и пробелы)
        auth_key = (settings.GIGACHAT_AUTH_KEY or "").strip().strip('"').strip("'")
        headers = {
            "Authorization": f"Basic {auth_key}",
            "RqUID": "00000000-0000-0000-0000-000000000000",
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json"
        }
        data = {"scope": settings.GIGACHAT_SCOPE}
        # На локальных машинах часто нет доверенного корня Сбера, поэтому отключаем проверку TLS (только для dev)
        verify_opt = settings.GIGACHAT_CA_BUNDLE or settings.GIGACHAT_VERIFY_SSL
        resp = requests.post(settings.GIGACHAT_OAUTH_URL, headers=headers, data=data, timeout=30, verify=verify_opt)
        if resp.status_code == 200:
            self.gigachat_token = resp.json().get("access_token")
            if not self.gigachat_token:
                raise Exception("GigaChat токен не получен")
            return self.gigachat_token
        raise Exception(f"GigaChat OAuth Error: {resp.status_code} - {resp.text}")
    
    # def _initialize_openai(self):
    #     """Инициализация OpenAI (отключено)"""
    #     raise Exception("OpenAI отключен. Используйте GigaChat.")

    def _initialize_gigachat(self):
        """Инициализация GigaChat"""
        if not settings.GIGACHAT_AUTH_KEY:
            raise Exception("GigaChat AUTH KEY не найден")

        import os
        self.gigachat_auth_key = settings.GIGACHAT_AUTH_KEY
        self.gigachat_oauth_url = settings.GIGACHAT_OAUTH_URL
        self.gigachat_api_base = settings.GIGACHAT_API_BASE.rstrip('/')
        self.gigachat_scope = settings.GIGACHAT_SCOPE
        self.gigachat_model = os.getenv("GIGACHAT_MODEL", "GigaChat")
        self.gigachat_token = None
        self.llm = "gigachat"
        print("✅ GigaChat настроен")
    
    def _initialize_vector_store(self):
        """Инициализация векторного хранилища с LangChain"""
        # Получаем LangChain векторное хранилище из VectorSearchService
        from app.services.vector_search import get_vector_search_service
        
        vector_service = get_vector_search_service()
        if not vector_service:
            raise Exception("VectorSearchService недоступен")
        
        print("✅ Используем VectorSearchService")
        self.vector_service = vector_service
        
        # Создаем цепочку анализа
        self.chain = self._create_chain()
        print("✅ VectorSearchService и цепочка анализа инициализированы")
    
    async def _retrieve_documents(self, query: str, k: int = 5) -> str:
        """Поиск релевантных документов через VectorSearchService"""
        if not self.vector_service:
            raise Exception("VectorSearchService недоступен")
        
        # Используем VectorSearchService similarity_search
        docs = await self.vector_service.similarity_search(query, k=k)
        if not docs:
            raise Exception("Не найдены релевантные документы в векторной базе")
        
        return "\n\n".join([doc.get("page_content", "") for doc in docs])
    
    def _create_chain(self):
        """Создание простой цепочки анализа без LangChain"""
        # Возвращаем простой объект с методом ainvoke
        class SimpleChain:
            def __init__(self, llm_service):
                self.llm_service = llm_service
            
            async def ainvoke(self, url):
                # Получаем контекст из векторной базы
                search_query = f"анализ сайта {url} на соответствие законодательству"
                relevant_docs = await self.llm_service._retrieve_documents(search_query)
                
                # Создаем промпт
                prompt = f"""
                Ты - эксперт по российскому законодательству. Проанализируй сайт по следующим критериям:

                Контекст законодательства РФ:
                {relevant_docs}

                URL сайта: {url}

                Проведи анализ и выяви:
                1. Нарушения требований законодательства РФ
                2. Рекомендации по устранению нарушений
                3. Соответствие требованиям к обработке персональных данных
                4. Соответствие требованиям к электронной коммерции
                5. Соответствие требованиям к рекламе

                Ответь в формате JSON с полями violations и recommendations.
                """
                
                return await self.llm_service._call_llm(prompt)
        
        return SimpleChain(self)
    
    
    async def analyze_website(self, url: str) -> Dict[str, Any]:
        """Анализ веб-сайта через LLM"""
        try:
            if not self.llm:
                raise Exception("LLM не инициализирован. Проверьте API ключи.")

            # Проверяем URL
            if not url.startswith(('http://', 'https://')):
                raise ValueError("URL должен начинаться с http:// или https://")
            
            # Формируем запрос для поиска релевантных документов
            search_query = f"анализ сайта {url} на соответствие законодательству"
            
            # Получаем релевантные документы через VectorSearchService
            relevant_docs = await self._retrieve_documents(search_query)
            
            # Запускаем анализ через LLM
            try:
                if self.llm == "yandex":
                    if self.chain:
                        # Используем цепочку анализа
                        print("🔗 Используем цепочку анализа с YandexGPT...")
                        analysis_result = await self.chain.ainvoke(url)
                        print("✅ Анализ через YandexGPT завершен успешно")
                    else:
                        # Fallback: прямой анализ
                        prompt = f"""
                        Ты - эксперт по российскому законодательству. Проанализируй сайт по следующим критериям:

                        Контекст законодательства РФ:
                        {relevant_docs}

                        URL сайта: {url}

                        Проведи анализ и выяви:
                        1. Нарушения требований законодательства РФ
                        2. Рекомендации по устранению нарушений
                        3. Соответствие требованиям к обработке персональных данных
                        4. Соответствие требованиям к электронной коммерции
                        5. Соответствие требованиям к рекламе

                        Ответь в формате JSON с полями violations и recommendations.
                        """
                        
                        analysis_result = await self._call_llm(prompt)
                        print("✅ Прямой анализ через YandexGPT завершен успешно")
                elif self.llm == "openai":
                    if self.chain:
                        # Используем цепочку анализа
                        print("🔗 Используем цепочку анализа с OpenAI...")
                        analysis_result = await self.chain.ainvoke(url)
                        print("✅ Анализ через OpenAI завершен успешно")
                    else:
                        # Fallback: прямой анализ
                        prompt = f"""
                        Ты - эксперт по российскому законодательству. Проанализируй сайт по следующим критериям:

                        Контекст законодательства РФ:
                        {relevant_docs}

                        URL сайта: {url}

                        Проведи анализ и выяви:
                        1. Нарушения требований законодательства РФ
                        2. Рекомендации по устранению нарушений
                        3. Соответствие требованиям к обработке персональных данных
                        4. Соответствие требованиям к электронной коммерции
                        5. Соответствие требованиям к рекламе

                        Ответь в формате JSON с полями violations и recommendations.
                        """
                        
                        analysis_result = await self._call_llm(prompt)
                        print("✅ Прямой анализ через OpenAI завершен успешно")
                else:
                    raise Exception("LLM недоступен или не настроен")
                    
            except Exception as llm_error:
                print(f"❌ Ошибка при вызове LLM: {str(llm_error)}")
                if "insufficient_balance" in str(llm_error).lower():
                    raise Exception("Недостаточно средств на балансе API. Пополните баланс или используйте другой API ключ.")
                elif "invalid_api_key" in str(llm_error).lower():
                    raise Exception("Неверный API ключ. Проверьте настройки в файле .env")
                raise
            
            return {
                "url": url,
                "analysis": analysis_result,
                "sources": relevant_docs,
                "status": "completed"
            }
            
        except ValueError as ve:
            print(f"❌ Ошибка валидации: {str(ve)}")
            raise ve
        except Exception as e:
            print(f"❌ Неожиданная ошибка: {str(e)}")
            raise e
    
    def get_available_models(self) -> Dict[str, str]:
        """Получение информации о доступных моделях"""
        if self.llm == "yandex":
            return {
                "provider": "YandexGPT",
                "model": "yandexgpt",
                "api_key": f"{self.yandex_api_key[:10]}...",
                "folder_id": self.yandex_folder_id
            }
        elif self.llm == "openai":
            return {
                "provider": "OpenAI",
                "model": "gpt-3.5-turbo",
                "api_key": f"{self.openai_api_key[:10]}..."
            }
        return {"provider": "Unknown", "model": "Unknown"}



    async def analyze_legal_compliance(self, prompt: str) -> str:
        """Анализ юридического соответствия через LLM"""
        try:
            if not self.llm:
                raise Exception("LLM не инициализирован")
            
            if self.llm == "yandex":
                print("🤖 Отправляем запрос в YandexGPT...")
                print(f"   Промпт: {prompt[:100]}...")
                
                # Подготавливаем HTTP запрос для YandexGPT (совместим с OpenAI)
                headers = {
                    "Authorization": f"Api-Key {self.yandex_api_key}",
                    "Content-Type": "application/json"
                }
                
                data = {
                    "modelUri": f"gpt://{self.yandex_folder_id}/yandexgpt",
                    "completionOptions": {
                        "stream": False,
                        "temperature": settings.LLM_TEMPERATURE,
                        "maxTokens": 2000
                    },
                    "messages": [
                        {"role": "system", "text": "Ты эксперт по российскому законодательству. Анализируй сайты на соответствие ФЗ-152, ФЗ-38, ФЗ-149. Отвечай ТОЛЬКО в формате JSON."},
                        {"role": "user", "text": prompt}
                    ]
                }
                
                # Отправляем HTTP запрос
                response = requests.post(self.yandex_url, headers=headers, json=data, timeout=30)
                
                if response.status_code == 200:
                    result = response.json()
                    
                    if 'result' in result and 'alternatives' in result['result'] and len(result['result']['alternatives']) > 0:
                        content = result['result']['alternatives'][0]['message']['text']
                        print("✅ Получен ответ от YandexGPT")
                        return content
                    else:
                        raise Exception("Пустой ответ от YandexGPT")
                else:
                    error_text = response.text
                    if "insufficient_quota" in error_text.lower():
                        raise Exception("Недостаточно средств на балансе API")
                    elif "invalid_api_key" in error_text.lower():
                        raise Exception("Неверный API ключ")
                    else:
                        raise Exception(f"YandexGPT Error: {response.status_code} - {error_text}")
            
            elif self.llm == "openai":
                print("🤖 Отправляем запрос в OpenAI через HTTP...")
                print(f"   Промпт: {prompt[:100]}...")
                
                # Подготавливаем HTTP запрос
                headers = {
                    "Authorization": f"Bearer {self.openai_api_key}",
                    "Content-Type": "application/json"
                }
                
                data = {
                    "model": "gpt-3.5-turbo",
                    "messages": [
                        {"role": "system", "content": "Ты эксперт по российскому законодательству. Анализируй сайты на соответствие ФЗ-152, ФЗ-38, ФЗ-149. Отвечай ТОЛЬКО в формате JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    "max_tokens": 2000,
                    "temperature": 0.1
                }
                
                # Отправляем HTTP запрос
                proxies = settings.get_requests_proxies()
                response = requests.post(self.openai_url, headers=headers, json=data, timeout=30, proxies=proxies)
                
                if response.status_code == 200:
                    result = response.json()
                    
                    if 'choices' in result and len(result['choices']) > 0:
                        content = result['choices'][0]['message']['content']
                        print("✅ Получен ответ от OpenAI")
                        return content
                    else:
                        raise Exception("Пустой ответ от OpenAI")
                else:
                    error_text = response.text
                    if "insufficient_quota" in error_text.lower():
                        raise Exception("Недостаточно средств на балансе API")
                    elif "invalid_api_key" in error_text.lower():
                        raise Exception("Неверный API ключ")
                    else:
                        raise Exception(f"HTTP Error: {response.status_code} - {error_text}")
            elif self.llm == "gigachat":
                print("🤖 Отправляем запрос в GigaChat...")
                # Обеспечиваем наличие токена
                token = self._gigachat_get_token()
                headers = {"Content-Type": "application/json", "Authorization": f"Bearer {token}"}
                data = {
                    "model": self.gigachat_model,
                    "messages": [
                        {"role": "system", "content": "Ты эксперт по российскому законодательству. Отвечай ТОЛЬКО в формате JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": settings.LLM_TEMPERATURE,
                    "max_tokens": 2000
                }
                url = f"{settings.GIGACHAT_API_BASE}/chat/completions"
                # Для локальной среды отключаем проверку TLS цепочки Сбера
                verify_opt = settings.GIGACHAT_CA_BUNDLE or settings.GIGACHAT_VERIFY_SSL
                resp = requests.post(url, headers=headers, json=data, timeout=30, verify=verify_opt)
                if resp.status_code == 200:
                    r = resp.json()
                    return r.get("choices", [{}])[0].get("message", {}).get("content", "")
                else:
                    raise Exception(f"GigaChat Error: {resp.status_code} - {resp.text}")
            else:
                raise Exception("Неизвестный тип LLM")
                
        except Exception as e:
            print(f"❌ Ошибка LLM анализа: {e}")
            raise e
    
    async def _call_llm(self, prompt: str) -> str:
        """Простой вызов LLM"""
        try:
            if self.llm in ("yandex", "openai", "gigachat"):
                # Используем существующий метод analyze_legal_compliance
                return await self.analyze_legal_compliance(prompt)
            else:
                raise Exception("LLM не настроен")
        except Exception as e:
            print(f"❌ Ошибка вызова LLM: {e}")
            return "Ошибка анализа"

# Создаём глобальный экземпляр сервиса
try:
    legal_service = LegalAnalysisService()
    print("✅ LegalAnalysisService создан и готов к работе")
except Exception as e:
    print(f"❌ Не удалось создать LegalAnalysisService: {e}")
    legal_service = None
