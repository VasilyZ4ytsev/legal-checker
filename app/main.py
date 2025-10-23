from fastapi import FastAPI, Request, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from app.db import settings

# Отладочная информация
print(f"🔍 Проверяем .env файл:")
print(f"   Текущая директория: {settings.HOST}:{settings.PORT}")
print(f"   Провайдер LLM по умолчанию: {settings.DEFAULT_LLM_PROVIDER}")
print(f"   GigaChat ключ: {'Да' if getattr(settings, 'GIGACHAT_AUTH_KEY', None) else 'Нет'}")

# Импорт маршрутов
from app.routes import link, lead, analysis, auth

# Создание FastAPI приложения
app = FastAPI(
    title="Legal Analysis Service",
    description="Микросервис юридической оценки сайтов",
    version="1.0.0"
)


# Настройка шаблонов и статических файлов
templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Подключение маршрутов
app.include_router(auth.router)
app.include_router(link.router)
app.include_router(lead.router)
app.include_router(analysis.router)

# Базовые маршруты для изучения
@app.get("/", response_class=HTMLResponse)
def read_root(request: Request):
    """Главная страница - страница менеджера для генерации ссылок (требует авторизации)"""
    return templates.TemplateResponse("manager.html", {"request": request})


@app.get("/auth/login", response_class=HTMLResponse)
def login_page(request: Request):
    """Страница авторизации для менеджеров"""
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/old-index", response_class=HTMLResponse)
def old_index_page(request: Request):
    """Редирект старой главной страницы на новую /"""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/", status_code=301)

@app.get("/manager", response_class=HTMLResponse)
def manager_redirect(request: Request):
    """Редирект со старого маршрута /manager на новую главную страницу /"""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/", status_code=301)

@app.get("/hello/{name}")
def read_name(name: str):
    """Маршрут с параметром пути"""
    return {"message": f"Привет, {name}!"}

@app.get("/items/")
def read_items(skip: int = 0, limit: int = 10):
    """Маршрут с параметрами запроса"""
    return {
        "skip": skip, 
        "limit": limit, 
        "items": [f"item_{i}" for i in range(skip, skip + limit)]
    }

# HTML маршруты
@app.get("/page/", response_class=HTMLResponse)
def read_page(request: Request):
    """Страница с HTML"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/analysis/{uuid}", response_class=HTMLResponse)
def analysis_page(request: Request, uuid: str):
    """Страница анализа с параметром"""
    # TODO: Получить реальные результаты анализа из БД
    raise HTTPException(status_code=404, detail="Результаты анализа не найдены. Требуется реальный анализ.")

@app.get("/leadcheck/{uuid}", response_class=HTMLResponse)
def leadcheck_page(request: Request, uuid: str):
    """Главная страница анализа для клиентов с поддержкой режимов"""
    from app.db import get_analysis_link_by_uuid, get_db_sync
    
    try:
        # Получаем данные ссылки из БД
        db = get_db_sync()
        link = get_analysis_link_by_uuid(db, uuid)
        
        if not link:
            raise HTTPException(status_code=404, detail="Ссылка не найдена")
        
        if link.is_expired():
            raise HTTPException(status_code=410, detail="Ссылка истекла")
        
        # Определяем режим и URL
        mode = link.mode.value
        url = link.url
        
        # Если режим client_preset и URL указан, показываем предустановленный сайт
        if mode == "client_preset" and url:
            # TODO: Запустить анализ если еще не запущен
            pass
        
        return templates.TemplateResponse(
            "leadcheck.html", 
            {
                "request": request, 
                "uuid": uuid,
                "url": url,
                "mode": mode,
                "link_data": link.to_dict()
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка получения данных: {str(e)}")

# Проверка здоровья API
@app.get("/health")
def health_check():
    """Проверка работоспособности API"""
    return {"status": "healthy", "service": "legal-analysis"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.HOST, port=settings.PORT) 