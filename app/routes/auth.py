from fastapi import APIRouter, Depends, HTTPException, status, Form
from datetime import timedelta
from app.auth import (
    authenticate_user, create_access_token, get_current_manager,
    ACCESS_TOKEN_EXPIRE_MINUTES
)

router = APIRouter(prefix="/auth", tags=["Авторизация"])

@router.post("/login")
async def login_for_access_token(
    username: str = Form(...),
    password: str = Form(...)
):
    """Вход в систему для менеджеров"""
    user = authenticate_user(username, password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверное имя пользователя или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Проверяем, что пользователь - менеджер
    if user["role"] != "manager":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ только для менеджеров"
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["username"]}, expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token, 
        "token_type": "bearer",
        "user": {
            "username": user["username"],
            "role": user["role"],
            "full_name": user["full_name"]
        }
    }

@router.get("/me")
async def read_users_me(current_manager: dict = Depends(get_current_manager)):
    """Получение информации о текущем менеджере"""
    return current_manager

@router.get("/test-manager")
async def test_manager_access(current_manager: dict = Depends(get_current_manager)):
    """Тестовый endpoint для проверки доступа менеджера"""
    return {
        "message": "Manager access granted",
        "user": current_manager["username"],
        "role": current_manager["role"]
    }

