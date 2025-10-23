from fastapi import APIRouter, Depends, HTTPException, Request
from app.db import (
    GenerateLinkRequest, 
    GenerateLinkResponse, 
    get_db_sync,
    create_analysis_link,
    get_analysis_link_by_uuid,
    validate_link_access,
    cleanup_expired_links
)
from app.auth import get_current_manager
from app.models import AnalysisMode, AnalysisStatus
from sqlalchemy.orm import Session
from typing import Dict, Any, List
import json

router = APIRouter(prefix="/api", tags=["links"])

@router.post("/generate-link", response_model=GenerateLinkResponse)
async def generate_link(
    request: GenerateLinkRequest,
    current_manager: dict = Depends(get_current_manager)
):
    """
    Генерация временной ссылки для анализа сайта
    Только для авторизованных менеджеров
    """
    
    # Валидация запроса
    if request.mode == AnalysisMode.MANAGER and request.url:
        raise HTTPException(
            status_code=400, 
            detail="URL не должен быть указан для режима 'manager' (менеджер указывает URL на странице анализа)"
        )
    
    if request.mode == AnalysisMode.CLIENT_PRESET and not request.url:
        raise HTTPException(
            status_code=400, 
            detail="URL обязателен для режима 'client_preset' (клиент анализирует предустановленный сайт)"
        )
    
    try:
        # Создаем ссылку в БД
        db = get_db_sync()
        link = create_analysis_link(
            db=db,
            mode=request.mode,
            created_by=current_manager["username"],
            url=str(request.url) if request.url else None,
            ttl_hours=request.ttl_hours
        )
        
        # Формируем полную ссылку с правильным доменом
        from app.db import settings
        # Для локального тестирования используем localhost
        if settings.HOST == "127.0.0.1":
            full_link = f"http://127.0.0.1:{settings.PORT}/leadcheck/{link.uuid}"
        else:
            full_link = f"http://ailegal.atmoo.ru/leadcheck/{link.uuid}"
        
        return GenerateLinkResponse(
            uuid=link.uuid,
            link=full_link,
            expires_at=link.expires_at,
            remaining_hours=link.get_remaining_time().total_seconds() / 3600
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Ошибка создания ссылки: {str(e)}"
        )

@router.post("/generate-link-public", response_model=GenerateLinkResponse)
async def generate_link_public(
    request: GenerateLinkRequest,
    req: Request
):
    """
    Публичная генерация временной ссылки для анализа сайта
    Без авторизации для тестирования
    """
    
    # Валидация запроса
    if request.mode == AnalysisMode.MANAGER and request.url:
        raise HTTPException(
            status_code=400, 
            detail="URL не должен быть указан для режима 'manager' (менеджер указывает URL на странице анализа)"
        )
    
    if request.mode == AnalysisMode.CLIENT_PRESET and not request.url:
        raise HTTPException(
            status_code=400, 
            detail="URL обязателен для режима 'client_preset' (клиент анализирует предустановленный сайт)"
        )
    
    try:
        # Создаем ссылку в БД
        db = get_db_sync()
        link = create_analysis_link(
            db=db,
            mode=request.mode,
            created_by="public_test",
            url=str(request.url) if request.url else None,
            ttl_hours=request.ttl_hours or 24  # По умолчанию 24 часа для тестирования
        )
        
        # Формируем полную ссылку с правильным доменом
        from app.db import settings
        # Для локального тестирования используем localhost
        if settings.HOST == "127.0.0.1":
            full_link = f"http://127.0.0.1:{settings.PORT}/leadcheck/{link.uuid}"
        else:
            full_link = f"http://ailegal.atmoo.ru/leadcheck/{link.uuid}"
        
        return GenerateLinkResponse(
            uuid=link.uuid,
            link=full_link,
            expires_at=link.expires_at,
            remaining_hours=link.get_remaining_time().total_seconds() / 3600
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Ошибка создания ссылки: {str(e)}"
        )

@router.get("/links/{link_uuid}")
async def get_link_info(
    link_uuid: str,
    current_manager: str = Depends(get_current_manager)
):
    """Получение информации о ссылке"""
    
    try:
        db = get_db_sync()
        link = get_analysis_link_by_uuid(db, link_uuid)
        
        if not link:
            raise HTTPException(status_code=404, detail="Ссылка не найдена")
        
        # Проверяем права доступа (админы видят все ссылки)
        if link.created_by != current_manager and current_manager != "admin":
            raise HTTPException(status_code=403, detail="Доступ запрещен")
        
        return link.to_dict()
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Ошибка получения информации о ссылке: {str(e)}"
        )

@router.get("/links", response_model=List[Dict[str, Any]])
async def get_manager_links(
    current_manager: str = Depends(get_current_manager),
    status: AnalysisStatus = None,
    limit: int = 50,
    offset: int = 0
):
    """Получение списка ссылок менеджера"""
    
    try:
        db = get_db_sync()
        
        # Базовый запрос
        query = db.query(AnalysisLink).filter(
            AnalysisLink.created_by == current_manager
        )
        
        # Фильтр по статусу
        if status:
            query = query.filter(AnalysisLink.status == status)
        
        # Пагинация
        links = query.order_by(AnalysisLink.created_at.desc()).offset(offset).limit(limit).all()
        
        return [link.to_dict() for link in links]
        
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Ошибка получения списка ссылок: {str(e)}"
        )

@router.delete("/links/{link_uuid}")
async def delete_link(
    link_uuid: str,
    current_manager: str = Depends(get_current_manager)
):
    """Удаление ссылки (только создатель или админ)"""
    
    try:
        db = get_db_sync()
        link = get_analysis_link_by_uuid(db, link_uuid)
        
        if not link:
            raise HTTPException(status_code=404, detail="Ссылка не найдена")
        
        # Проверяем права доступа
        if link.created_by != current_manager and current_manager != "admin":
            raise HTTPException(status_code=403, detail="Доступ запрещен")
        
        # Удаляем ссылку
        db.delete(link)
        db.commit()
        
        return {"message": "Ссылка успешно удалена"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Ошибка удаления ссылки: {str(e)}"
        )

@router.post("/links/cleanup")
async def cleanup_links(
    current_manager: str = Depends(get_current_manager)
):
    """Очистка истекших ссылок (только админы)"""
    
    if current_manager != "admin":
        raise HTTPException(status_code=403, detail="Требуются права администратора")
    
    try:
        db = get_db_sync()
        count = cleanup_expired_links(db)
        
        return {
            "message": f"Очищено {count} истекших ссылок",
            "cleaned_count": count
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Ошибка очистки ссылок: {str(e)}"
        )

@router.get("/links/{link_uuid}/validate")
async def validate_link(link_uuid: str):
    """Публичная валидация ссылки (без авторизации)"""
    
    try:
        db = get_db_sync()
        is_valid, link, message = validate_link_access(db, link_uuid)
        
        if not is_valid:
            return {
                "valid": False,
                "message": message,
                "link": link.to_dict() if link else None
            }
        
        return {
            "valid": True,
            "message": message,
            "link": link.to_dict(),
            "remaining_hours": link.get_remaining_time().total_seconds() / 3600
        }
        
    except Exception as e:
        return {
            "valid": False,
            "message": f"Ошибка валидации: {str(e)}",
            "link": None
        }

@router.put("/links/{link_uuid}/url")
async def update_link_url(
    link_uuid: str,
    request: dict,
    current_manager: str = Depends(get_current_manager)
):
    """Обновление URL ссылки (только создатель или админ)"""
    
    try:
        # Валидация запроса
        if "url" not in request:
            raise HTTPException(status_code=400, detail="URL обязателен")
        
        url = request["url"]
        if not url or not url.strip():
            raise HTTPException(status_code=400, detail="URL не может быть пустым")
        
        # Простая валидация URL
        if not url.startswith(('http://', 'https://')):
            raise HTTPException(status_code=400, detail="URL должен начинаться с http:// или https://")
        
        db = get_db_sync()
        link = get_analysis_link_by_uuid(db, link_uuid)
        
        if not link:
            raise HTTPException(status_code=404, detail="Ссылка не найдена")
        
        # Проверяем права доступа
        if link.created_by != current_manager and current_manager != "admin":
            raise HTTPException(status_code=403, detail="Доступ запрещен")
        
        # Проверяем, что ссылка не истекла
        if link.is_expired():
            raise HTTPException(status_code=410, detail="Ссылка истекла")
        
        # Обновляем URL
        old_url = link.url
        link.url = url.strip()
        
        # Сбрасываем статус анализа, так как URL изменился
        link.status = AnalysisStatus.PENDING
        
        db.commit()
        
        return {
            "message": "URL успешно обновлен",
            "old_url": old_url,
            "new_url": link.url,
            "status": link.status.value
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Ошибка обновления URL: {str(e)}"
        ) 