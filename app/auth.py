"""
Простая система аутентификации для демонстрации
В продакшене должна быть заменена на реальную систему
"""

from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from datetime import datetime, timedelta
from typing import Optional

# Простые учетные данные для демонстрации
DEMO_USERS = {
    "manager": {
        "username": "manager",
        "password": "password123",
        "role": "manager",
        "full_name": "Менеджер системы"
    }
}

# Секретный ключ для JWT (в продакшене должен быть в переменных окружения)
SECRET_KEY = "your-secret-key-here-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

security = HTTPBearer()

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Создание JWT токена"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str):
    """Проверка JWT токена"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            return None
        return username
    except jwt.PyJWTError:
        return None

def authenticate_user(username: str, password: str):
    """Аутентификация пользователя"""
    if username in DEMO_USERS:
        user = DEMO_USERS[username]
        if user["password"] == password:
            return user
    return None

def get_current_manager(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Получение текущего авторизованного менеджера"""
    token = credentials.credentials
    username = verify_token(token)
    if username is None:
        raise HTTPException(
            status_code=401,
            detail="Недействительный токен авторизации",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if username not in DEMO_USERS:
        raise HTTPException(
            status_code=403,
            detail="Недостаточно прав для доступа"
        )
    
    user = DEMO_USERS[username]
    if user["role"] != "manager":
        raise HTTPException(
            status_code=403,
            detail="Доступ только для менеджеров"
        )
    
    return user

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Получение текущего авторизованного пользователя"""
    token = credentials.credentials
    username = verify_token(token)
    if username is None:
        raise HTTPException(
            status_code=401,
            detail="Недействительный токен авторизации",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if username not in DEMO_USERS:
        raise HTTPException(
            status_code=403,
            detail="Пользователь не найден"
        )
    
    return DEMO_USERS[username]

