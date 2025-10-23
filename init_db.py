#!/usr/bin/env python3
"""
Скрипт для инициализации базы данных MVP
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.models import Base
from app.db import engine
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy import inspect

def init_database():
    """Инициализация базы данных"""
    print("🔧 Инициализация базы данных...")
    
    try:
        # Создаем все таблицы (кросс-СУБД)
        Base.metadata.create_all(bind=engine)
        print("✅ Таблицы созданы успешно")

        # Проверяем подключение и список таблиц независимо от СУБД
        insp = inspect(engine)
        tables = insp.get_table_names()
        print(f"📊 Созданные таблицы: {tables}")
        
        print("✅ База данных инициализирована успешно!")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка инициализации БД: {e}")
        return False

if __name__ == "__main__":
    init_database()
