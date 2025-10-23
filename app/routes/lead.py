from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from datetime import datetime, timezone
from pydantic import BaseModel
from typing import Optional
import uuid as uuid_lib
from app.db import get_db_sync, create_lead, get_leads_from_db, get_lead_by_id, delete_lead

router = APIRouter(prefix="/api", tags=["leads"])
templates = Jinja2Templates(directory="app/templates")

# Модели для лидов
class LeadRequest(BaseModel):
    contact: str
    consent: bool

class LeadResponse(BaseModel):
    success: bool
    message: str
    lead_id: Optional[str] = None

# Временное хранилище лидов больше не используется - данные сохраняются в БД

# Убран дублирующий маршрут /leadcheck/{uuid} - он определен в main.py

@router.post("/lead/{uuid}", response_model=LeadResponse)
async def save_lead(uuid: str, lead_data: LeadRequest):
    """
    Сохранение лида (контактных данных клиента) в базу данных
    """
    try:
        # Валидация данных
        if not lead_data.contact or not lead_data.contact.strip():
            raise HTTPException(status_code=400, detail="Контактные данные обязательны")
        
        if not lead_data.consent:
            raise HTTPException(status_code=400, detail="Необходимо согласие с политикой")
        
        # Проверяем формат контакта
        contact = lead_data.contact.strip()
        if not is_valid_contact(contact):
            raise HTTPException(
                status_code=400, 
                detail="Неверный формат контакта. Используйте телефон (+7XXXXXXXXXX) или Telegram (@username)"
            )
        
        # Получаем сессию базы данных
        db = get_db_sync()
        
        # Сохраняем лид в базу данных
        lead = create_lead(db, uuid, contact, lead_data.consent)
        
        return LeadResponse(
            success=True,
            message="Спасибо! Мы свяжемся с вами в течение дня",
            lead_id=str(lead.id)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Ошибка сохранения лида: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка сохранения лида: {str(e)}")

@router.get("/leads", response_model=dict)
async def get_leads():
    """
    Получение списка лидов из базы данных (для менеджеров)
    """
    try:
        # Получаем сессию базы данных
        db = get_db_sync()
        
        # Получаем все лиды из БД
        leads = get_leads_from_db(db)
        
        # Преобразуем в список словарей
        leads_list = [lead.to_dict() for lead in leads]
        
        return {
            "total": len(leads_list),
            "leads": leads_list
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка получения лидов: {str(e)}")

def is_valid_contact(contact: str) -> bool:
    """
    Проверка корректности контакта
    """
    import re
    
    # Телефон: +7XXXXXXXXXX или 8XXXXXXXXXX
    phone_regex = r'^(\+7|8)\d{10}$'
    
    # Telegram: @username
    telegram_regex = r'^@[a-zA-Z0-9_]{5,32}$'
    
    return bool(re.match(phone_regex, contact) or re.match(telegram_regex, contact))

@router.get("/leads/{lead_id}")
async def get_lead(lead_id: int):
    """
    Получение конкретного лида по ID
    """
    try:
        db = get_db_sync()
        lead = get_lead_by_id(db, lead_id)
        
        if not lead:
            raise HTTPException(status_code=404, detail="Лид не найден")
        
        return lead.to_dict()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка получения лида: {str(e)}")

@router.delete("/leads/{lead_id}")
async def delete_lead_endpoint(lead_id: int):
    """
    Удаление лида по ID
    """
    try:
        db = get_db_sync()
        success = delete_lead(db, lead_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Лид не найден")
        
        return {"success": True, "message": f"Лид с ID {lead_id} успешно удален"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка удаления лида: {str(e)}") 