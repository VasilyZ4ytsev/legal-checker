# 🚀 Инструкция по развертыванию Legal Checker

## 📋 Данные для подключения

**Домен:** ailegal.atmoo.ru  
**База данных:** ailegal_atmoo_db  
**Пользователь БД:** ailegal_db_user  
**Пароль БД:** sizgeq-7zemga-qyfsoF

## ⚡ Быстрый старт (5 минут)

### 1. Подготовка сервера

Убедитесь, что на сервере установлены:
- Python 3.10+
- PostgreSQL
- pip

### 2. Загрузка проекта

```bash
# Распакуйте архив проекта на сервере
unzip legal_checker.zip
cd legal_checker
```

### 3. Создание конфигурации

```bash
# Скопируйте пример конфигурации
cp env.example .env

# Отредактируйте .env файл
nano .env
```

**Важно:** Обновите в .env файле:
- `OPENAI_API_KEY` - ваш ключ OpenAI
- `SECRET_KEY` - уникальный секретный ключ

### 4. Установка зависимостей

```bash
# Создание виртуального окружения
python -m venv venv

# Активация (Linux/Mac)
source venv/bin/activate

# Активация (Windows)
venv\Scripts\activate

# Установка зависимостей
pip install -r requirements.txt
```

### 5. Настройка базы данных

```bash
# Создание базы данных (если не существует)
sudo -u postgres createdb ailegal_atmoo_db

# Создание пользователя (если не существует)
sudo -u postgres psql -c "CREATE USER ailegal_db_user WITH PASSWORD 'sizgeq-7zemga-qyfsoF';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE ailegal_atmoo_db TO ailegal_db_user;"

# Инициализация таблиц
python init_db.py
```

### 6. Построение векторного индекса

```bash
python vector/build_index.py
```

### 7. Запуск сервиса

```bash
# Для разработки
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Для продакшена (с Gunicorn)
pip install gunicorn
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

## 🔍 Проверка работы

- **Главная страница:** http://ailegal.atmoo.ru
- **API документация:** http://ailegal.atmoo.ru/docs
- **Проверка здоровья:** http://ailegal.atmoo.ru/health

## 🌐 Настройка Nginx (опционально)

Создайте конфигурацию Nginx:

```nginx
server {
    listen 80;
    server_name ailegal.atmoo.ru;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 🚨 Важные моменты

1. **OpenAI API ключ** - обязателен для работы LLM
2. **PostgreSQL** - должен быть установлен и запущен
3. **Порт 8000** - должен быть открыт для внешнего доступа
4. **Домен** - настройте DNS на IP сервера
5. **SSL** - рекомендуется настроить HTTPS

## 📞 Устранение неполадок

### Проблемы с подключением к БД
```bash
# Проверка подключения
psql -h localhost -U ailegal_db_user -d ailegal_atmoo_db
```

### Проблемы с векторной базой
```bash
# Пересборка индекса
rm -rf vector/chroma_db
python vector/build_index.py
```

### Проблемы с зависимостями
```bash
# Обновление зависимостей
pip install --upgrade -r requirements.txt
```

## 📊 Мониторинг

- Логи приложения выводятся в консоль
- Для продакшена рекомендуется настроить systemd сервис
- Мониторинг через `/health` endpoint

---
**Проект готов к развертыванию!** ✅
