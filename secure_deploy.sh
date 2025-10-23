#!/bin/bash
# Скрипт безопасного развертывания Legal Checker

set -e

echo "🔒 Начинаем безопасное развертывание Legal Checker"

# Обновление системы
echo "📦 Обновление системы..."
sudo apt update && sudo apt upgrade -y

# Установка базовых пакетов
echo "🔧 Установка базовых пакетов..."
sudo apt install -y python3 python3-pip python3-venv nginx certbot python3-certbot-nginx ufw

# Настройка firewall
echo "🔥 Настройка firewall..."
sudo ufw allow 22    # SSH
sudo ufw allow 80    # HTTP
sudo ufw allow 443   # HTTPS
sudo ufw --force enable

# Создание пользователя для приложения
echo "👤 Создание пользователя для приложения..."
sudo useradd -m -s /bin/bash legalchecker
sudo usermod -aG sudo legalchecker

# Клонирование проекта
echo "📥 Клонирование проекта..."
cd /home/legalchecker
sudo -u legalchecker git clone https://git.ades.ru/webbes/webbes.git
cd webbes
sudo -u legalchecker git checkout legal_checker

# Создание виртуального окружения
echo "🐍 Создание виртуального окружения..."
sudo -u legalchecker python3 -m venv venv
sudo -u legalchecker ./venv/bin/pip install --upgrade pip

# Установка безопасных зависимостей
echo "📚 Установка зависимостей..."
sudo -u legalchecker ./venv/bin/pip install -r requirements_secure.txt

# Проверка безопасности
echo "🛡️ Проверка безопасности..."
sudo -u legalchecker ./venv/bin/pip install safety pip-audit
sudo -u legalchecker ./venv/bin/safety check -r requirements_secure.txt
sudo -u legalchecker ./venv/bin/pip-audit -r requirements_secure.txt

# Создание .env файла
echo "⚙️ Создание конфигурации..."
sudo -u legalchecker cp env.example .env
echo "⚠️ Не забудьте отредактировать .env файл с вашими настройками!"

# Настройка Nginx
echo "🌐 Настройка Nginx..."
sudo cp nginx_config.conf /etc/nginx/sites-available/ailegal.atmoo.ru
sudo ln -sf /etc/nginx/sites-available/ailegal.atmoo.ru /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx

# Получение SSL сертификата
echo "🔐 Получение SSL сертификата..."
sudo certbot --nginx -d ailegal.atmoo.ru --non-interactive --agree-tos --email admin@atmoo.ru

# Создание systemd сервиса
echo "🔧 Создание systemd сервиса..."
sudo tee /etc/systemd/system/legalchecker.service > /dev/null <<EOF
[Unit]
Description=Legal Checker FastAPI Application
After=network.target

[Service]
User=legalchecker
Group=legalchecker
WorkingDirectory=/home/legalchecker/webbes
Environment="PATH=/home/legalchecker/webbes/venv/bin"
ExecStart=/home/legalchecker/webbes/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable legalchecker

echo "✅ Развертывание завершено!"
echo ""
echo "📋 Следующие шаги:"
echo "1. Отредактируйте .env файл: nano /home/legalchecker/webbes/.env"
echo "2. Инициализируйте БД: sudo -u legalchecker ./venv/bin/python init_db.py"
echo "3. Постройте векторный индекс: sudo -u legalchecker ./venv/bin/python vector/build_index.py"
echo "4. Запустите сервис: sudo systemctl start legalchecker"
echo "5. Проверьте статус: sudo systemctl status legalchecker"
echo ""
echo "🌐 Сайт будет доступен по адресу: https://ailegal.atmoo.ru"



