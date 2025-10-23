"""
Сервис для парсинга и анализа содержимого веб-сайтов
"""
import asyncio
import aiohttp
from typing import Dict, Any, List, Optional, Set
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin, urlparse
import json
from collections import deque
import os
from datetime import datetime

class WebsiteParser:
    """Сервис для парсинга веб-сайтов"""
    
    def __init__(self):
        self.session = None
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    
    async def __aenter__(self):
        """Асинхронный контекстный менеджер - вход"""
        self.session = aiohttp.ClientSession(
            headers={"User-Agent": self.user_agent},
            timeout=aiohttp.ClientTimeout(total=30)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Асинхронный контекстный менеджер - выход"""
        if self.session:
            await self.session.close()
    
    async def parse_website(self, url: str) -> Dict[str, Any]:
        """
        Основной метод парсинга сайта
        
        Args:
            url: URL сайта для анализа
            
        Returns:
            Словарь с проанализированным содержимым
        """
        try:
            print(f"🌐 Начинаем парсинг сайта: {url}")
            
            # Получаем HTML содержимое
            html_content = await self._fetch_url(url)
            if not html_content:
                raise Exception("Не удалось получить HTML содержимое сайта")
            
            # Парсим HTML
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Анализируем содержимое
            main_content_data = self._extract_main_content(soup)
            analysis = {
                "url": url,
                "title": self._extract_title(soup),
                "main_content": main_content_data["clean_text"],
                "structured_content": main_content_data["structured_content"],
                "content_info": {
                    "word_count": main_content_data["word_count"],
                    "extraction_method": main_content_data["extraction_method"]
                },
                "forms": self._extract_forms(soup, url),
                "policies": self._extract_policies(soup, url),
                "meta_tags": self._extract_meta_tags(soup),
                "cookies_info": self._extract_cookies_info(soup),
                "contact_info": self._extract_contact_info(soup),
                "advertising": self._extract_advertising_info(soup),
                "data_collection": self._extract_data_collection_info(soup),
                "legal_issues": self._identify_legal_issues(soup, url)
            }
            
            print(f"✅ Парсинг завершен для {url}")
            return analysis
            
        except Exception as e:
            print(f"❌ Ошибка парсинга сайта {url}: {e}")
            raise Exception(f"Ошибка парсинга сайта: {e}")
    
    async def crawl_website(self, start_url: str, max_pages: int = 50, max_depth: int = 3) -> Dict[str, Any]:
        """
        Автоматический обход сайта (crawler)

        Args:
            start_url: Начальный URL для обхода
            max_pages: Максимальное количество страниц для обработки
            max_depth: Максимальная глубина обхода

        Returns:
            Словарь с результатами обхода всех страниц
        """
        print(f"🕷️ Начинаем автоматический парсинг сайта: {start_url}")

        visited_urls: Set[str] = set()
        url_queue = deque([(start_url, 0)])  # (url, depth)
        crawled_data = {}

        while url_queue and len(crawled_data) < max_pages:
            current_url, depth = url_queue.popleft()

            # Пропускаем если уже посещали или превысили глубину
            if current_url in visited_urls or depth > max_depth:
                continue

            visited_urls.add(current_url)
            print(f"📄 Парсим страницу {len(crawled_data) + 1}/{min(max_pages, len(url_queue) + len(crawled_data) + 1)}: {current_url}")

            try:
                # Парсим текущую страницу
                page_data = await self.parse_website(current_url)
                crawled_data[current_url] = {
                    **page_data,
                    "depth": depth,
                    "crawled_at": asyncio.get_event_loop().time()
                }

                # Если глубина не превышена, добавляем новые ссылки
                if depth < max_depth:
                    new_links = await self._extract_links(current_url)
                    for link in new_links:
                        if link not in visited_urls and len(crawled_data) + len(url_queue) < max_pages:
                            url_queue.append((link, depth + 1))

            except Exception as e:
                print(f"❌ Ошибка при обходе {current_url}: {e}")
                raise Exception(f"Ошибка при обходе {current_url}: {e}")

        result = {
            "start_url": start_url,
            "total_pages": len(crawled_data),
            "max_pages_requested": max_pages,
            "max_depth": max_depth,
            "pages": crawled_data,
            "summary": self._create_crawl_summary(crawled_data)
        }

        print(f"✅ Автоматический парсинг завершен. Обработано {len(crawled_data)} страниц")
        return result

    async def _extract_links(self, base_url: str) -> List[str]:
        """
        Извлечение всех ссылок со страницы

        Args:
            base_url: URL страницы для анализа

        Returns:
            Список уникальных ссылок на тот же домен
        """
        try:
            html_content = await self._fetch_url(base_url)
            if not html_content:
                return []

            soup = BeautifulSoup(html_content, 'html.parser')
            base_domain = urlparse(base_url).netloc
            links = set()

            # Ищем все ссылки
            for link in soup.find_all('a', href=True):
                href = link['href'].strip()
                if not href or href.startswith('#') or href.startswith('mailto:') or href.startswith('tel:'):
                    continue

                # Преобразуем относительную ссылку в абсолютную
                full_url = urljoin(base_url, href)

                # Проверяем, что ссылка ведет на тот же домен
                if self._is_same_domain(full_url, base_domain):
                    links.add(full_url)

            return list(links)

        except Exception as e:
            print(f"❌ Ошибка извлечения ссылок с {base_url}: {e}")
            return []

    def _is_same_domain(self, url: str, base_domain: str) -> bool:
        """
        Проверка, что URL принадлежит тому же домену

        Args:
            url: Проверяемый URL
            base_domain: Базовый домен

        Returns:
            True если домены совпадают
        """
        try:
            parsed = urlparse(url)
            return parsed.netloc == base_domain or parsed.netloc == 'www.' + base_domain
        except:
            return False

    def _create_crawl_summary(self, crawled_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Создание сводки по результатам обхода

        Args:
            crawled_data: Данные всех обработанных страниц

        Returns:
            Сводная информация
        """
        summary = {
            "total_pages": len(crawled_data),
            "forms_found": 0,
            "policies_found": 0,
            "legal_issues_found": 0,
            "contact_info_found": 0,
            "avg_content_length": 0
        }

        total_content_length = 0
        pages_with_forms = 0
        pages_with_policies = 0
        pages_with_legal_issues = 0
        pages_with_contacts = 0

        for page_data in crawled_data.values():
            # Анализ форм
            if page_data.get("forms") and len(page_data["forms"]) > 0:
                summary["forms_found"] += len(page_data["forms"])
                pages_with_forms += 1

            # Анализ политик
            if page_data.get("policies", {}).get("found"):
                summary["policies_found"] += 1
                pages_with_policies += 1

            # Анализ юридических проблем
            legal_issues = page_data.get("legal_issues", [])
            if legal_issues:
                summary["legal_issues_found"] += len(legal_issues)
                pages_with_legal_issues += 1

            # Анализ контактной информации
            contact_info = page_data.get("contact_info", {})
            if any(contact_info.get(key) for key in ["phone", "email", "company_name"]):
                summary["contact_info_found"] += 1
                pages_with_contacts += 1

            # Длина контента
            content = page_data.get("main_content", "")
            total_content_length += len(content)

        summary["avg_content_length"] = total_content_length // max(1, len(crawled_data))
        summary["pages_with_forms"] = pages_with_forms
        summary["pages_with_policies"] = pages_with_policies
        summary["pages_with_legal_issues"] = pages_with_legal_issues
        summary["pages_with_contacts"] = pages_with_contacts

        return summary

    async def process_forms(self, url: str) -> Dict[str, Any]:
        """
        Обработка форм на странице (заполнение и отправка)

        Args:
            url: URL страницы с формами

        Returns:
            Результаты обработки форм
        """
        print(f"📝 Начинаем обработку форм на странице: {url}")

        try:
            html_content = await self._fetch_url(url)
            if not html_content:
                return {"error": "Не удалось получить содержимое страницы"}

            soup = BeautifulSoup(html_content, 'html.parser')
            forms = soup.find_all('form')

            if not forms:
                return {"forms_found": 0, "forms_processed": 0, "results": []}

            results = []
            processed_count = 0

            for i, form in enumerate(forms):
                try:
                    form_result = await self._process_single_form(url, form, i)
                    results.append(form_result)
                    if form_result["success"]:
                        processed_count += 1
                except Exception as e:
                    print(f"❌ Ошибка обработки формы {i+1}: {e}")
                    results.append({
                        "form_index": i,
                        "success": False,
                        "error": str(e),
                        "action": form.get('action', ''),
                        "method": form.get('method', 'GET')
                    })

            return {
                "forms_found": len(forms),
                "forms_processed": processed_count,
                "results": results,
                "summary": self._create_form_processing_summary(results)
            }

        except Exception as e:
            print(f"❌ Ошибка обработки форм на {url}: {e}")
            return {"error": str(e), "forms_found": 0, "forms_processed": 0, "results": []}

    async def _process_single_form(self, base_url: str, form: BeautifulSoup, form_index: int) -> Dict[str, Any]:
        """
        Обработка одной формы

        Args:
            base_url: Базовый URL страницы
            form: HTML элемент формы
            form_index: Индекс формы на странице

        Returns:
            Результат обработки формы
        """
        action = urljoin(base_url, form.get('action', ''))
        method = form.get('method', 'GET').upper()

        # Анализируем поля формы
        form_data = self._extract_form_data(form)

        result = {
            "form_index": form_index,
            "action": action,
            "method": method,
            "fields": form_data["fields"],
            "success": False,
            "response_status": None,
            "response_content": None,
            "errors": []
        }

        # Заполняем форму тестовыми данными
        filled_data = self._fill_form_with_test_data(form_data["fields"])

        try:
            # Отправляем форму
            async with self.session.request(
                method=method,
                url=action,
                data=filled_data if method == 'POST' else None,
                params=filled_data if method == 'GET' else None,
                allow_redirects=True,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                result["response_status"] = response.status
                result["response_content"] = await response.text()

                if response.status in [200, 201, 202]:
                    result["success"] = True
                    print(f"✅ Форма {form_index + 1} успешно отправлена (HTTP {response.status})")
                else:
                    result["errors"].append(f"HTTP {response.status}: {response.reason}")

        except Exception as e:
            result["errors"].append(f"Ошибка отправки: {str(e)}")
            print(f"❌ Ошибка отправки формы {form_index + 1}: {e}")

        return result

    def _extract_form_data(self, form: BeautifulSoup) -> Dict[str, Any]:
        """
        Извлечение данных формы

        Args:
            form: HTML элемент формы

        Returns:
            Данные формы
        """
        fields = []

        # Обрабатываем все типы полей
        for field in form.find_all(['input', 'textarea', 'select']):
            field_info = {
                "name": field.get('name', ''),
                "type": field.get('type', field.name),
                "required": field.get('required') is not None,
                "placeholder": field.get('placeholder', ''),
                "value": field.get('value', '')
            }

            # Для select получаем опции
            if field.name == 'select':
                options = []
                for option in field.find_all('option'):
                    options.append({
                        "value": option.get('value', ''),
                        "text": option.get_text(strip=True)
                    })
                field_info["options"] = options

            if field_info["name"]:  # Только поля с именами
                fields.append(field_info)

        return {"fields": fields}

    def _fill_form_with_test_data(self, fields: List[Dict[str, Any]]) -> Dict[str, str]:
        """
        Заполнение формы тестовыми данными

        Args:
            fields: Список полей формы

        Returns:
            Словарь с заполненными данными
        """
        test_data = {}

        for field in fields:
            field_name = field["name"]
            field_type = field["type"].lower()

            # Пропускаем кнопки и скрытые поля
            if field_type in ['submit', 'button', 'hidden', 'file']:
                continue

            # Генерируем тестовые данные в зависимости от типа поля
            if field_type == 'email':
                test_data[field_name] = 'test@example.com'
            elif field_type == 'password':
                test_data[field_name] = 'testpassword123'
            elif field_type == 'tel' or 'phone' in field_name.lower():
                test_data[field_name] = '+7-999-999-99-99'
            elif field_type == 'number':
                test_data[field_name] = '123'
            elif field_type == 'date':
                test_data[field_name] = '1990-01-01'
            elif field_type == 'url':
                test_data[field_name] = 'https://example.com'
            elif field["options"]:  # Select с опциями
                # Выбираем первую непустую опцию
                for option in field["options"]:
                    if option["value"] and option["value"] != "":
                        test_data[field_name] = option["value"]
                        break
                else:
                    test_data[field_name] = field["options"][0]["value"] if field["options"] else ""
            else:
                # Текстовые поля - генерируем на основе имени или плейсхолдера
                placeholder = field.get("placeholder", "").lower()
                name = field_name.lower()

                if 'name' in name or 'имя' in placeholder:
                    test_data[field_name] = 'Тестовое Имя'
                elif 'surname' in name or 'фамили' in placeholder:
                    test_data[field_name] = 'Тестовая Фамилия'
                elif 'email' in name or 'почта' in placeholder:
                    test_data[field_name] = 'test@example.com'
                elif 'phone' in name or 'телефон' in placeholder:
                    test_data[field_name] = '+7-999-999-99-99'
                elif 'message' in name or 'сообщение' in placeholder:
                    test_data[field_name] = 'Тестовое сообщение для проверки формы'
                elif 'comment' in name or 'комментарий' in placeholder:
                    test_data[field_name] = 'Тестовый комментарий'
                else:
                    test_data[field_name] = f'Тестовые данные для {field_name}'

        return test_data

    def _create_form_processing_summary(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Создание сводки по обработке форм

        Args:
            results: Результаты обработки форм

        Returns:
            Сводная информация
        """
        summary = {
            "total_forms": len(results),
            "successful_submissions": 0,
            "failed_submissions": 0,
            "common_errors": {},
            "response_codes": {}
        }

        for result in results:
            if result["success"]:
                summary["successful_submissions"] += 1
            else:
                summary["failed_submissions"] += 1

            # Анализируем коды ответов
            status = result.get("response_status")
            if status:
                summary["response_codes"][status] = summary["response_codes"].get(status, 0) + 1

            # Анализируем ошибки
            for error in result.get("errors", []):
                summary["common_errors"][error] = summary["common_errors"].get(error, 0) + 1

        return summary

    async def _fetch_url(self, url: str) -> Optional[str]:
        """Получение HTML содержимого по URL"""
        try:
            async with self.session.get(url, allow_redirects=True) as response:
                if response.status == 200:
                    return await response.text()
                else:
                    print(f"⚠️ HTTP {response.status} для {url}")
                    return None
        except Exception as e:
            print(f"❌ Ошибка получения {url}: {e}")
            return None
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Извлечение заголовка страницы"""
        title_tag = soup.find('title')
        if title_tag:
            return title_tag.get_text(strip=True)
        
        # Ищем заголовки H1-H6
        for i in range(1, 7):
            h_tag = soup.find(f'h{i}')
            if h_tag:
                return h_tag.get_text(strip=True)
        
        return "Без заголовка"
    
    def _extract_main_content(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """
        Интеллектуальное извлечение основного содержимого с анализом структуры

        Returns:
            Словарь с различными типами извлеченного контента
        """
        # Удаляем шумовые элементы
        for tag in soup(['script', 'style', 'nav', 'header', 'footer', 'aside', 'noscript']):
            tag.decompose()
        
        # Стратегия 1: Ищем семантические контейнеры
        content_candidates = [
            soup.find('main'),
            soup.find('article'),
            soup.find('div', {'class': re.compile(r'\b(content|main|post|entry)\b')}),
            soup.find('div', {'id': re.compile(r'\b(content|main|post|entry)\b')}),
            soup.find('section', {'class': re.compile(r'\b(content|main)\b')})
        ]

        main_content = None
        for candidate in content_candidates:
            if candidate:
                main_content = candidate
                break

        # Стратегия 2: Анализируем структуру страницы
        if not main_content:
            main_content = self._find_content_by_structure(soup)

        # Стратегия 3: Используем весь body если ничего не нашли
        if not main_content:
            main_content = soup.find('body') or soup

        # Извлекаем структурированный контент
        structured_content = self._extract_structured_content(main_content)

        # Извлекаем чистый текст
        clean_text = self._extract_clean_text(main_content)

        return {
            "clean_text": clean_text,
            "structured_content": structured_content,
            "word_count": len(clean_text.split()) if clean_text else 0,
            "extraction_method": "semantic"
        }

    def _find_content_by_structure(self, soup: BeautifulSoup) -> Optional[BeautifulSoup]:
        """
        Поиск основного контента по структуре страницы

        Args:
            soup: BeautifulSoup объект страницы

        Returns:
            Найденный контейнер с основным контентом или None
        """
        # Ищем контейнеры с максимальным количеством текста
        candidates = []

        # Ищем все div'ы с текстовым содержимым
        for div in soup.find_all('div'):
            text_content = div.get_text(strip=True)
            if len(text_content) > 100:  # Минимум 100 символов
                candidates.append((div, len(text_content)))

        if not candidates:
            return None

        # Сортируем по количеству текста
        candidates.sort(key=lambda x: x[1], reverse=True)

        # Возвращаем контейнер с наибольшим количеством текста
        best_candidate = candidates[0][0]

        # Проверяем, что это не навигация или sidebar
        if self._is_content_container(best_candidate):
            return best_candidate

        # Если первый кандидат не подходит, пробуем следующие
        for candidate, _ in candidates[1:3]:  # Проверяем топ-3
            if self._is_content_container(candidate):
                return candidate

        return best_candidate

    def _is_content_container(self, element: BeautifulSoup) -> bool:
        """
        Проверка, является ли элемент контейнером основного контента

        Args:
            element: HTML элемент для проверки

        Returns:
            True если элемент подходит для основного контента
        """
        # Проверяем классы и ID
        classes = element.get('class', [])
        element_id = element.get('id', '')

        # Исключаем навигацию и сайдбары
        exclude_patterns = [
            r'\b(nav|navigation|menu|sidebar|aside|footer|header)\b',
            r'\b(ads|advertisement|banner)\b',
            r'\b(widget|social|share)\b'
        ]

        for pattern in exclude_patterns:
            for class_name in classes:
                if re.search(pattern, class_name, re.IGNORECASE):
                    return False
            if re.search(pattern, element_id, re.IGNORECASE):
                return False

        # Проверяем соотношение текста к HTML
        text_content = element.get_text(strip=True)
        html_content = str(element)

        if len(html_content) > 0:
            text_ratio = len(text_content) / len(html_content)
            # Хороший контент должен иметь достаточное количество текста
            if text_ratio < 0.1:  # Менее 10% текста
                return False

        return True

    def _extract_structured_content(self, element: BeautifulSoup) -> Dict[str, Any]:
        """
        Извлечение структурированного контента

        Args:
            element: HTML элемент с контентом

        Returns:
            Структурированный контент
        """
        structured = {
            "headings": [],
            "paragraphs": [],
            "lists": [],
            "links": [],
            "tables": []
        }

        # Извлекаем заголовки
        for level in range(1, 7):
            headings = element.find_all(f'h{level}')
            for heading in headings:
                structured["headings"].append({
                    "level": level,
                    "text": heading.get_text(strip=True)
                })

        # Извлекаем параграфы
        paragraphs = element.find_all('p')
        for p in paragraphs:
            text = p.get_text(strip=True)
            if len(text) > 20:  # Только значимые параграфы
                structured["paragraphs"].append(text)

        # Извлекаем списки
        for list_tag in element.find_all(['ul', 'ol']):
            list_items = []
            for li in list_tag.find_all('li'):
                list_items.append(li.get_text(strip=True))
            if list_items:
                structured["lists"].append({
                    "type": list_tag.name,
                    "items": list_items
                })

        # Извлекаем ссылки
        for link in element.find_all('a', href=True):
            structured["links"].append({
                "text": link.get_text(strip=True),
                "href": link['href']
            })

        # Извлекаем таблицы
        for table in element.find_all('table'):
            table_data = []
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                row_data = [cell.get_text(strip=True) for cell in cells]
                if row_data:
                    table_data.append(row_data)
            if table_data:
                structured["tables"].append(table_data)

        return structured

    def _extract_clean_text(self, element: BeautifulSoup) -> str:
        """
        Извлечение и очистка текста

        Args:
            element: HTML элемент

        Returns:
            Очищенный текст
        """
        # Получаем текст с сохранением структуры
        text = element.get_text(separator=' ', strip=True)

        # Удаляем лишние пробелы и переносы строк
        text = re.sub(r'\s+', ' ', text)

        # Удаляем специальные символы, сохраняя пунктуацию
        text = re.sub(r'[^\w\sа-яёА-ЯЁ.,!?;:()–—-]', '', text)

        # Удаляем повторяющиеся знаки препинания
        text = re.sub(r'[.,!?;:]{2,}', lambda m: m.group()[0], text)

        # Очищаем от очень коротких фрагментов
        words = text.split()
        if len(words) < 10:
            return ""

        # Ограничиваем длину
        if len(text) > 5000:
            text = text[:5000] + "..."

        return text
    
    def _extract_forms(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Извлечение форм с сайта"""
        forms = []
        
        for form in soup.find_all('form'):
            form_info = {
                "action": urljoin(base_url, form.get('action', '')),
                "method": form.get('method', 'GET'),
                "fields": []
            }
            
            # Анализируем поля формы
            for field in form.find_all(['input', 'textarea', 'select']):
                field_type = field.get('type', field.name)
                field_name = field.get('name', '')
                field_required = field.get('required') is not None
                
                if field_name:  # Только поля с именами
                    form_info["fields"].append({
                        "type": field_type,
                        "name": field_name,
                        "required": field_required,
                        "placeholder": field.get('placeholder', '')
                    })
            
            forms.append(form_info)
        
        return forms
    
    def _extract_policies(self, soup: BeautifulSoup, base_url: str) -> Dict[str, Any]:
        """Извлечение информации о политиках"""
        policies = {
            "privacy_policy": None,
            "terms_of_service": None,
            "cookie_policy": None,
            "found": False
        }
        
        # Ищем ссылки на политики
        policy_keywords = {
            "privacy_policy": ["политика конфиденциальности", "политика персональных данных", "privacy policy"],
            "terms_of_service": ["условия использования", "пользовательское соглашение", "terms of service"],
            "cookie_policy": ["политика cookies", "использование cookies", "cookie policy"]
        }
        
        for policy_type, keywords in policy_keywords.items():
            for keyword in keywords:
                link = soup.find('a', href=True, string=re.compile(keyword, re.IGNORECASE))
                if link:
                    policies[policy_type] = urljoin(base_url, link['href'])
                    policies["found"] = True
                    break
        
        return policies
    
    def _extract_meta_tags(self, soup: BeautifulSoup) -> Dict[str, str]:
        """Извлечение мета-тегов"""
        meta_tags = {}
        
        for meta in soup.find_all('meta'):
            name = meta.get('name') or meta.get('property')
            content = meta.get('content', '')
            
            if name and content:
                meta_tags[name] = content
        
        return meta_tags
    
    def _extract_cookies_info(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Анализ информации о cookies"""
        cookies_info = {
            "banner_found": False,
            "policy_link": None,
            "consent_required": False
        }
        
        # Ищем баннер cookies
        cookie_keywords = ["cookie", "куки", "файлы cookie", "cookies"]
        for keyword in cookie_keywords:
            if soup.find(string=re.compile(keyword, re.IGNORECASE)):
                cookies_info["banner_found"] = True
                break
        
        # Ищем ссылку на политику cookies
        cookie_link = soup.find('a', href=True, string=re.compile('cookie|куки', re.IGNORECASE))
        if cookie_link:
            cookies_info["policy_link"] = cookie_link['href']
        
        return cookies_info
    
    def _extract_contact_info(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Извлечение контактной информации"""
        contact_info = {
            "phone": [],
            "email": [],
            "address": [],
            "company_name": None
        }
        
        # Ищем телефоны
        phone_pattern = r'[\+]?[7-8]?[\s\-\(]?[0-9]{3}[\s\-\)]?[\s\-]?[0-9]{3}[\s\-]?[0-9]{2}[\s\-]?[0-9]{2}'
        phone_matches = re.findall(phone_pattern, soup.get_text())
        contact_info["phone"] = list(set(phone_matches))
        
        # Ищем email
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        email_matches = re.findall(email_pattern, soup.get_text())
        contact_info["email"] = list(set(email_matches))
        
        # Ищем название компании
        company_patterns = [
            r'ООО\s+["«]([^»"]+)["»]',
            r'ИП\s+["«]([^»"]+)["»]',
            r'АО\s+["«]([^»"]+)["»]'
        ]
        
        for pattern in company_patterns:
            match = re.search(pattern, soup.get_text())
            if match:
                contact_info["company_name"] = match.group(1)
                break
        
        return contact_info
    
    def _extract_advertising_info(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Анализ рекламной информации"""
        ad_info = {
            "ads_found": False,
            "age_restrictions": False,
            "disclaimer_found": False
        }
        
        # Ищем рекламные блоки
        ad_keywords = ["реклама", "advertisement", "sponsored", "рекламный"]
        for keyword in ad_keywords:
            if soup.find(string=re.compile(keyword, re.IGNORECASE)):
                ad_info["ads_found"] = True
                break
        
        # Ищем возрастные ограничения
        age_keywords = ["18+", "16+", "14+", "возрастные ограничения"]
        for keyword in age_keywords:
            if soup.find(string=re.compile(keyword, re.IGNORECASE)):
                ad_info["age_restrictions"] = True
                break
        
        return ad_info
    
    def _extract_data_collection_info(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Анализ сбора данных"""
        data_info = {
            "personal_data_collection": False,
            "consent_required": False,
            "data_processing_info": False
        }
        
        # Ищем сбор персональных данных
        personal_data_keywords = [
            "персональные данные", "personal data", "обработка данных",
            "согласие на обработку", "consent to processing"
        ]
        
        for keyword in personal_data_keywords:
            if soup.find(string=re.compile(keyword, re.IGNORECASE)):
                data_info["personal_data_collection"] = True
                break
        
        # Ищем требование согласия
        consent_keywords = ["согласие", "consent", "разрешение", "permission"]
        for keyword in consent_keywords:
            if soup.find(string=re.compile(keyword, re.IGNORECASE)):
                data_info["consent_required"] = True
                break
        
        return data_info
    
    def _identify_legal_issues(self, soup: BeautifulSoup, url: str) -> List[str]:
        """Выявление потенциальных юридических проблем"""
        issues = []
        
        # Проверяем наличие обязательных элементов
        if not soup.find('title'):
            issues.append("Отсутствует заголовок страницы (title)")
        
        # Проверяем политику конфиденциальности
        privacy_link = soup.find('a', href=True, string=re.compile('конфиденциальность|privacy', re.IGNORECASE))
        if not privacy_link:
            issues.append("Отсутствует ссылка на политику конфиденциальности")
        
        # Проверяем информацию о cookies
        if not soup.find(string=re.compile('cookie|куки', re.IGNORECASE)):
            issues.append("Отсутствует информация об использовании cookies")
        
        # Проверяем контактную информацию
        if not soup.find(string=re.compile('контакт|contact|обратная связь', re.IGNORECASE)):
            issues.append("Отсутствует контактная информация")
        
        return issues
    


    def save_crawl_results(self, crawl_data: Dict[str, Any], output_dir: str = "crawl_results") -> str:
        """
        Сохранение результатов автоматического парсинга

        Args:
            crawl_data: Данные результатов обхода
            output_dir: Директория для сохранения

        Returns:
            Путь к сохраненному файлу
        """
        # Создаем директорию если не существует
        os.makedirs(output_dir, exist_ok=True)

        # Генерируем имя файла на основе URL и времени
        start_url = crawl_data.get("start_url", "unknown")
        domain = urlparse(start_url).netloc.replace(".", "_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"crawl_{domain}_{timestamp}.json"
        filepath = os.path.join(output_dir, filename)

        # Сохраняем данные
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(crawl_data, f, ensure_ascii=False, indent=2)

        print(f"💾 Результаты парсинга сохранены в: {filepath}")
        return filepath

    def load_crawl_results(self, filepath: str) -> Dict[str, Any]:
        """
        Загрузка сохраненных результатов парсинга

        Args:
            filepath: Путь к файлу с результатами

        Returns:
            Загруженные данные парсинга

        Raises:
            FileNotFoundError: Если файл не найден
            json.JSONDecodeError: Если файл поврежден
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            print(f"📂 Результаты парсинга загружены из: {filepath}")
            return data
        except FileNotFoundError:
            raise FileNotFoundError(f"Файл результатов не найден: {filepath}")
        except json.JSONDecodeError as e:
            raise json.JSONDecodeError(f"Ошибка чтения JSON файла {filepath}: {e}")

    def save_page_results(self, page_data: Dict[str, Any], output_dir: str = "page_results") -> str:
        """
        Сохранение результатов парсинга одной страницы

        Args:
            page_data: Данные страницы
            output_dir: Директория для сохранения

        Returns:
            Путь к сохраненному файлу
        """
        # Создаем директорию если не существует
        os.makedirs(output_dir, exist_ok=True)

        # Генерируем имя файла
        url = page_data.get("url", "unknown")
        domain = urlparse(url).netloc.replace(".", "_")
        path_hash = hash(url) % 10000  # Для группировки файлов
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"page_{domain}_{path_hash}_{timestamp}.json"
        filepath = os.path.join(output_dir, filename)

        # Сохраняем данные
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(page_data, f, ensure_ascii=False, indent=2)

        print(f"💾 Результаты страницы сохранены в: {filepath}")
        return filepath

    def export_to_csv(self, crawl_data: Dict[str, Any], output_file: str) -> str:
        """
        Экспорт результатов парсинга в CSV формат

        Args:
            crawl_data: Данные результатов обхода
            output_file: Путь к выходному файлу

        Returns:
            Путь к созданному файлу
        """
        import csv

        pages = crawl_data.get("pages", {})

        with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = [
                'url', 'title', 'word_count', 'forms_count', 'policies_found',
                'legal_issues_count', 'depth', 'extraction_method'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            for url, page_data in pages.items():
                row = {
                    'url': url,
                    'title': page_data.get('title', ''),
                    'word_count': page_data.get('content_info', {}).get('word_count', 0),
                    'forms_count': len(page_data.get('forms', [])),
                    'policies_found': 1 if page_data.get('policies', {}).get('found') else 0,
                    'legal_issues_count': len(page_data.get('legal_issues', [])),
                    'depth': page_data.get('depth', 0),
                    'extraction_method': page_data.get('content_info', {}).get('extraction_method', '')
                }
                writer.writerow(row)

        print(f"📊 Данные экспортированы в CSV: {output_file}")
        return output_file

    def export_to_html_report(self, crawl_data: Dict[str, Any], output_file: str) -> str:
        """
        Экспорт результатов парсинга в HTML отчет

        Args:
            crawl_data: Данные результатов обхода
            output_file: Путь к выходному файлу

        Returns:
            Путь к созданному файлу
        """
        pages = crawl_data.get("pages", {})
        summary = crawl_data.get("summary", {})

        html_content = f"""
        <!DOCTYPE html>
        <html lang="ru">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Отчет парсинга: {crawl_data.get('start_url', 'Неизвестно')}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .summary {{ background-color: #f5f5f5; padding: 15px; border-radius: 5px; margin-bottom: 20px; }}
                .page {{ margin-bottom: 15px; border: 1px solid #ddd; padding: 10px; border-radius: 5px; }}
                .page h3 {{ margin-top: 0; color: #333; }}
                .page-info {{ color: #666; font-size: 0.9em; }}
                .issues {{ color: #d9534f; }}
                .success {{ color: #5cb85c; }}
                .stats {{ display: flex; gap: 20px; flex-wrap: wrap; }}
                .stat {{ background-color: #e9ecef; padding: 10px; border-radius: 3px; }}
            </style>
        </head>
        <body>
            <h1>Отчет автоматического парсинга сайта</h1>
            <div class="summary">
                <h2>Сводка</h2>
                <p><strong>Начальный URL:</strong> {crawl_data.get('start_url', 'Неизвестно')}</p>
                <p><strong>Обработано страниц:</strong> {summary.get('total_pages', 0)}</p>
                <p><strong>Максимальная глубина:</strong> {crawl_data.get('max_depth', 0)}</p>

                <div class="stats">
                    <div class="stat">
                        <strong>Форм найдено:</strong> {summary.get('forms_found', 0)}
                    </div>
                    <div class="stat">
                        <strong>Политик найдено:</strong> {summary.get('pages_with_policies', 0)}
                    </div>
                    <div class="stat">
                        <strong>Страниц с проблемами:</strong> {summary.get('pages_with_legal_issues', 0)}
                    </div>
                    <div class="stat">
                        <strong>Среднее кол-во слов:</strong> {summary.get('avg_content_length', 0)}
                    </div>
                </div>
            </div>

            <h2>Обработанные страницы</h2>
        """

        for url, page_data in pages.items():
            legal_issues = page_data.get('legal_issues', [])
            forms_count = len(page_data.get('forms', []))
            word_count = page_data.get('content_info', {}).get('word_count', 0)
            depth = page_data.get('depth', 0)

            html_content += f"""
            <div class="page">
                <h3><a href="{url}" target="_blank">{page_data.get('title', 'Без заголовка')}</a></h3>
                <div class="page-info">
                    <strong>URL:</strong> {url}<br>
                    <strong>Глубина:</strong> {depth} |
                    <strong>Слов:</strong> {word_count} |
                    <strong>Форм:</strong> {forms_count}
                    {'<span class="issues"> | ⚠️ Есть проблемы</span>' if legal_issues else '<span class="success"> | ✅ OK</span>'}
                </div>
                {'<div><strong>Проблемы:</strong> ' + ', '.join(legal_issues) + '</div>' if legal_issues else ''}
            </div>
            """

        html_content += """
        </body>
        </html>
        """

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)

        print(f"📄 HTML отчет создан: {output_file}")
        return output_file

    def list_saved_results(self, results_dir: str = "crawl_results") -> List[Dict[str, Any]]:
        """
        Получение списка сохраненных результатов

        Args:
            results_dir: Директория с результатами

        Returns:
            Список информации о сохраненных файлах
        """
        if not os.path.exists(results_dir):
            return []

        results = []
        for filename in os.listdir(results_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(results_dir, filename)
                try:
                    # Читаем только метаданные файла
                    stat = os.stat(filepath)
                    results.append({
                        'filename': filename,
                        'filepath': filepath,
                        'size': stat.st_size,
                        'modified': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                    })
                except OSError:
                    continue

        # Сортируем по времени модификации (новые сначала)
        results.sort(key=lambda x: x['modified'], reverse=True)
        return results


# Создаем глобальный экземпляр парсера
website_parser = WebsiteParser()
