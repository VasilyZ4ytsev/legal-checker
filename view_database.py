#!/usr/bin/env python3
"""
Просмотр содержимого базы данных legal_checker.db
"""
import sqlite3
import sys
import os
from datetime import datetime

def view_database():
    """Просмотр всех таблиц и данных в базе"""
    db_path = "legal_checker.db"
    
    if not os.path.exists(db_path):
        print(f"❌ База данных {db_path} не найдена!")
        return
    
    print("🗄️ ПРОСМОТР БАЗЫ ДАННЫХ legal_checker.db")
    print("=" * 60)
    
    try:
        # Подключаемся к базе данных
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Получаем список всех таблиц
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        print(f"📊 Найдено таблиц: {len(tables)}")
        
        for table in tables:
            table_name = table[0]
            print(f"\n📋 ТАБЛИЦА: {table_name}")
            print("-" * 40)
            
            # Получаем структуру таблицы
            cursor.execute(f"PRAGMA table_info({table_name});")
            columns = cursor.fetchall()
            
            print("Структура таблицы:")
            for col in columns:
                col_id, col_name, col_type, not_null, default_val, pk = col
                pk_mark = " (PK)" if pk else ""
                not_null_mark = " NOT NULL" if not_null else ""
                print(f"  {col_name}: {col_type}{not_null_mark}{pk_mark}")
            
            # Получаем количество записей
            cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
            count = cursor.fetchone()[0]
            print(f"\nКоличество записей: {count}")
            
            if count > 0:
                # Получаем все данные
                cursor.execute(f"SELECT * FROM {table_name};")
                rows = cursor.fetchall()
                
                print("Данные:")
                for i, row in enumerate(rows, 1):
                    print(f"  {i}. {row}")
                    
                    # Для таблицы leads показываем более подробно
                    if table_name == "leads" and len(row) >= 5:
                        lead_id, link_uuid, name, email, phone, company, position, contact, consent, created_at = row
                        print(f"     ID: {lead_id}")
                        print(f"     UUID анализа: {link_uuid}")
                        print(f"     Контакт: {contact}")
                        print(f"     Согласие: {consent}")
                        print(f"     Создан: {created_at}")
                        print()
            
            print()
        
        conn.close()
        print("✅ Просмотр базы данных завершен")
        
    except Exception as e:
        print(f"❌ Ошибка при просмотре базы данных: {e}")

def view_leads_only():
    """Просмотр только таблицы leads"""
    db_path = "legal_checker.db"
    
    if not os.path.exists(db_path):
        print(f"❌ База данных {db_path} не найдена!")
        return
    
    print("👥 ПРОСМОТР ЛИДОВ В БАЗЕ ДАННЫХ")
    print("=" * 50)
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Проверяем существование таблицы leads
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='leads';")
        if not cursor.fetchone():
            print("❌ Таблица 'leads' не найдена!")
            return
        
        # Получаем все лиды
        cursor.execute("SELECT * FROM leads ORDER BY created_at DESC;")
        leads = cursor.fetchall()
        
        print(f"📊 Найдено лидов: {len(leads)}")
        print()
        
        if len(leads) == 0:
            print("📭 Лиды не найдены")
        else:
            for i, lead in enumerate(leads, 1):
                lead_id, link_uuid, name, email, phone, company, position, contact, consent, created_at = lead
                
                print(f"👤 ЛИД #{i}")
                print(f"   ID: {lead_id}")
                print(f"   UUID анализа: {link_uuid}")
                print(f"   Контакт: {contact}")
                print(f"   Согласие: {'✅ Да' if consent else '❌ Нет'}")
                print(f"   Создан: {created_at}")
                
                if name:
                    print(f"   Имя: {name}")
                if email:
                    print(f"   Email: {email}")
                if phone:
                    print(f"   Телефон: {phone}")
                if company:
                    print(f"   Компания: {company}")
                if position:
                    print(f"   Должность: {position}")
                
                print()
        
        conn.close()
        print("✅ Просмотр лидов завершен")
        
    except Exception as e:
        print(f"❌ Ошибка при просмотре лидов: {e}")

def view_analysis_links():
    """Просмотр таблицы analysis_links"""
    db_path = "legal_checker.db"
    
    if not os.path.exists(db_path):
        print(f"❌ База данных {db_path} не найдена!")
        return
    
    print("🔗 ПРОСМОТР ССЫЛОК АНАЛИЗА")
    print("=" * 50)
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Проверяем существование таблицы analysis_links
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='analysis_links';")
        if not cursor.fetchone():
            print("❌ Таблица 'analysis_links' не найдена!")
            return
        
        # Получаем все ссылки
        cursor.execute("SELECT * FROM analysis_links ORDER BY created_at DESC;")
        links = cursor.fetchall()
        
        print(f"📊 Найдено ссылок: {len(links)}")
        print()
        
        if len(links) == 0:
            print("📭 Ссылки не найдены")
        else:
            for i, link in enumerate(links, 1):
                link_id, uuid, mode, url, created_by, created_at, expires_at, is_active, status = link
                
                print(f"🔗 ССЫЛКА #{i}")
                print(f"   ID: {link_id}")
                print(f"   UUID: {uuid}")
                print(f"   Режим: {mode}")
                print(f"   URL: {url or 'Не указан'}")
                print(f"   Создана: {created_by}")
                print(f"   Создана: {created_at}")
                print(f"   Истекает: {expires_at}")
                print(f"   Активна: {'✅ Да' if is_active else '❌ Нет'}")
                print(f"   Статус: {status}")
                print()
        
        conn.close()
        print("✅ Просмотр ссылок завершен")
        
    except Exception as e:
        print(f"❌ Ошибка при просмотре ссылок: {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "leads":
            view_leads_only()
        elif command == "links":
            view_analysis_links()
        elif command == "all":
            view_database()
        else:
            print("Использование:")
            print("  python view_database.py all     - просмотр всех таблиц")
            print("  python view_database.py leads   - просмотр только лидов")
            print("  python view_database.py links   - просмотр только ссылок")
    else:
        print("Использование:")
        print("  python view_database.py all     - просмотр всех таблиц")
        print("  python view_database.py leads   - просмотр только лидов")
        print("  python view_database.py links   - просмотр только ссылок")
