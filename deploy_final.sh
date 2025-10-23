#!/bin/bash

echo "🚀 ПОЛНОЕ РАЗВЕРТЫВАНИЕ LEGAL CHECKER НА СЕРВЕРЕ"
echo "================================================"

# Переходим в директорию проекта
cd /root/webbes

echo "📁 Рабочая директория: $(pwd)"

# Обновляем проект из git
echo "🔄 Обновление проекта из git..."
git pull origin legal_checker

# Удаляем старое виртуальное окружение
echo "🗑️ Удаление старого venv..."
rm -rf venv

# Создаем новое виртуальное окружение
echo "🐍 Создание нового виртуального окружения..."
python3 -m venv venv

# Активируем виртуальное окружение
echo "⚡ Активация виртуального окружения..."
source venv/bin/activate

# Обновляем pip
echo "📦 Обновление pip..."
pip install --upgrade pip

# Устанавливаем зависимости
echo "📚 Установка зависимостей..."
pip install -r requirements.txt

# Очищаем кэш Python
echo "🧹 Очистка кэша Python..."
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -name "*.pyc" -delete 2>/dev/null || true

# Инициализируем базу данных
echo "🗄️ Инициализация базы данных..."
PYTHONPATH=. python3 -c "
from app.db import init_database
result = init_database()
print('✅ База данных инициализирована' if result else '❌ Ошибка инициализации БД')
"

# Строим векторный индекс
echo "🔍 Построение векторного индекса..."
PYTHONPATH=. python3 vector/build_index.py

# Проверяем работу сервиса
echo "🧪 Тестирование сервиса..."
PYTHONPATH=. python3 -c "
try:
    from app.services.vector_search import VectorSearchService
    service = VectorSearchService()
    print('✅ VectorSearchService работает корректно')
except Exception as e:
    print(f'❌ Ошибка VectorSearchService: {e}')
"

# Запускаем сервис
echo "🚀 Запуск сервиса..."
echo "Сервис будет доступен на http://127.0.0.1:8000"
echo "Для остановки нажмите Ctrl+C"

PYTHONPATH=. uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
