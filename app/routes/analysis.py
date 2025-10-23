from fastapi import APIRouter, HTTPException, Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse
from app.services.llm_service import legal_service
from app.services.checklist_engine import checklist_engine
from app.db import AnalysisResult
from app.services.legal_analyzer import get_legal_analyzer
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
import asyncio
import uuid

router = APIRouter(prefix="/analysis", tags=["analysis"])
templates = Jinja2Templates(directory="app/templates")

# Модели данных
class Violation(BaseModel):
    title: str
    description: str
    severity: str
    law_reference: str

class Recommendation(BaseModel):
    title: str
    description: str
    priority: str
    example: Optional[str] = None

class Source(BaseModel):
    title: str
    description: str
    date: str
    articles: str

class AnalysisResponse(BaseModel):
    uuid: str
    url: str
    status: str
    status_message: str
    summary: str
    compliance_score: int
    violations: List[Violation]
    recommendations: List[Recommendation]
    sources: List[Source]

@router.post("/analyze/{uuid}")
async def analyze_site(uuid: str, request: Request):
    """API эндпоинт для анализа сайта"""
    try:
        # Получаем данные из запроса
        body = await request.json()
        url = body.get("url")
        
        if not url:
            raise HTTPException(status_code=400, detail="URL обязателен")
        
        # Используем RAG анализатор
        try:
            legal_analyzer = get_legal_analyzer()
            # Проверяем доступность анализатора
            print(f"🔍 Проверяем legal_analyzer: {legal_analyzer}")
            print(f"🔍 VectorSearchService доступен: {legal_analyzer.vector_search is not None}")
            
            # Запускаем анализ
            analysis_result = await legal_analyzer.analyze_website(url)
            
            # Добавляем UUID к результату
            analysis_result["uuid"] = uuid
            
            return analysis_result
            
        except Exception as e:
            # Никаких fallback'ов - только реальный LLM
            print(f"❌ RAG анализатор недоступен: {e}")
            raise HTTPException(status_code=500, detail=f"LLM анализ недоступен: {str(e)}")
        
    except Exception as e:
        print(f"❌ Ошибка анализа: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка анализа: {str(e)}")

# Fallback анализ убран - только реальный LLM

@router.get("/{uuid}", response_class=HTMLResponse)
async def analysis_page(request: Request, uuid: str):
    """Страница анализа с результатом LLM"""
    # Получаем результаты анализа из БД или выдаем ошибку
    raise HTTPException(status_code=404, detail="Результаты анализа не найдены. Требуется реальный анализ.")

from pydantic import BaseModel

class AnalyzeRequest(BaseModel):
    url: str

@router.post("/analyze")
async def analyze_website(request: AnalyzeRequest) -> Dict[str, Any]:
    """API endpoint для анализа сайта через LLM"""
    try:
        # Генерируем UUID для анализа
        analysis_id = str(uuid.uuid4())
        
        # Запускаем анализ асинхронно
        result = await legal_service.analyze_website(request.url)
        
        if result["status"] == "failed":
            raise HTTPException(status_code=500, detail=result["error"])
        
        # Преобразуем результат в структурированный формат
        analysis_result = AnalysisResponse(
            uuid=analysis_id,
            url=request.url,
            status="completed",
            status_message="Анализ успешно завершен",
            summary=result["analysis"],
            compliance_score=calculate_compliance_score(result),
            violations=extract_violations(result),
            recommendations=extract_recommendations(result),
            sources=extract_sources(result)
        )
        
        return analysis_result.dict()
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/status/{uuid}")
async def get_analysis_status(uuid: str) -> Dict[str, Any]:
    """Получение статуса анализа"""
    try:
        # В реальном приложении здесь будет получение статуса из БД
        return {
            "uuid": uuid,
            "status": "completed",
            "status_message": "Анализ успешно завершен",
            "progress": 100
        }
    except Exception as e:
        raise HTTPException(status_code=404, detail="Анализ не найден")

@router.get("/api/models")
async def get_available_models() -> Dict[str, Any]:
    """Получение информации о доступных LLM моделях"""
    try:
        models_info = legal_service.get_available_models()
        return {
            "status": "success",
            "models": models_info
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }

# Вспомогательные функции
def calculate_compliance_score(result: Dict[str, Any]) -> int:
    """Расчет процента соответствия законодательству"""
    # Здесь будет логика расчета на основе количества и серьезности нарушений
    return 65

def extract_violations(result: Dict[str, Any]) -> List[Violation]:
    """Извлечение нарушений из результата анализа"""
    # Здесь будет логика извлечения нарушений из текста LLM
    return [
        Violation(
            title="Отсутствие политики конфиденциальности",
            description="На сайте не размещена политика обработки персональных данных",
            severity="Высокий",
            law_reference="ст. 18.1 ФЗ-152"
        )
    ]

def extract_recommendations(result: Dict[str, Any]) -> List[Recommendation]:
    """Извлечение рекомендаций из результата анализа"""
    # Здесь будет логика извлечения рекомендаций из текста LLM
    return [
        Recommendation(
            title="Разместить политику конфиденциальности",
            description="Необходимо разработать и разместить политику",
            priority="Высокий",
            example="/privacy-policy"
        )
    ]

def extract_sources(result: Dict[str, Any]) -> List[Source]:
    """Извлечение источников из результата анализа"""
    # Здесь будет логика извлечения источников из текста LLM
    return [
        Source(
            title="ФЗ-152 «О персональных данных»",
            description="Основной закон, регулирующий обработку ПД",
            date="27.07.2006",
            articles="ст. 9, 18.1"
        )
    ]


# Модели данных для Checklist Engine
class ChecklistRequest(BaseModel):
    url: str
    export_format: Optional[str] = "json"

class StructuredReportRequest(BaseModel):
    url: str
    export_format: Optional[str] = "html"


@router.post("/checklist")
async def generate_checklist(request: ChecklistRequest) -> Dict[str, Any]:
    """Генерация чек-листа соответствия требованиям"""
    try:
        legal_analyzer = get_legal_analyzer()

        checklist_result = await legal_analyzer.generate_compliance_checklist(request.url)

        return {
            "status": "success",
            "checklist": checklist_result
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка генерации чек-листа: {str(e)}")


@router.post("/structured-report")
async def create_structured_report(request: StructuredReportRequest) -> Dict[str, Any]:
    """Создание структурированного отчета с чек-листами"""
    try:
        legal_analyzer = get_legal_analyzer()

        report_result = await legal_analyzer.create_structured_report(
            request.url,
            request.export_format
        )

        return {
            "status": "success",
            "report": report_result
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка создания отчета: {str(e)}")


@router.post("/export-report")
async def export_analysis_report(request: Request) -> Dict[str, Any]:
    """Экспорт результатов анализа в различных форматах"""
    try:
        body = await request.json()
        analysis_result = body.get("analysis_result")
        format_type = body.get("format", "html")
        filename = body.get("filename")

        if not analysis_result:
            raise HTTPException(status_code=400, detail="Необходимо передать результаты анализа")

        legal_analyzer = get_legal_analyzer()

        exported_file = legal_analyzer.export_analysis_report(
            analysis_result,
            format_type,
            filename
        )

        return {
            "status": "success",
            "exported_file": exported_file,
            "format": format_type
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка экспорта: {str(e)}")


@router.get("/reports")
async def list_saved_reports() -> Dict[str, Any]:
    """Получение списка сохраненных отчетов"""
    try:
        if checklist_engine is None:
            raise HTTPException(status_code=500, detail="Checklist Engine недоступен")

        reports = checklist_engine.list_saved_results()

        return {
            "status": "success",
            "reports": reports,
            "count": len(reports)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка получения списка отчетов: {str(e)}")


@router.get("/report/{filename}")
async def get_saved_report(filename: str) -> Dict[str, Any]:
    """Получение сохраненного отчета по имени файла"""
    try:
        if checklist_engine is None:
            raise HTTPException(status_code=500, detail="Checklist Engine недоступен")

        # Ищем файл во всех директориях отчетов
        search_paths = ["reports", "crawl_results", "page_results"]
        report_data = None

        for path in search_paths:
            try:
                full_path = f"{path}/{filename}"
                report_data = checklist_engine.load_crawl_results(full_path)
                break
            except:
                continue

        if report_data is None:
            raise HTTPException(status_code=404, detail="Отчет не найден")

        return {
            "status": "success",
            "filename": filename,
            "report": report_data
        }

    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Отчет не найден")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка загрузки отчета: {str(e)}")


@router.get("/checklist-engine/status")
async def get_checklist_engine_status() -> Dict[str, Any]:
    """Получение статуса Checklist Engine"""
    try:
        status_info = {
            "available": checklist_engine is not None,
            "service": "Checklist Engine",
            "version": "1.0.0",
            "features": [
                "Структурированные отчеты",
                "Чек-листы нарушений",
                "Экспорт в JSON/HTML/CSV",
                "Категоризация нарушений",
                "Приоритизация исправлений"
            ]
        }

        if checklist_engine is not None:
            # Получаем информацию о сохраненных отчетах
            reports_count = len(checklist_engine.list_saved_results())
            status_info["reports_count"] = reports_count
            status_info["output_directory"] = str(checklist_engine.output_dir)

        return {
            "status": "success" if checklist_engine else "unavailable",
            "info": status_info
        }

    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }
