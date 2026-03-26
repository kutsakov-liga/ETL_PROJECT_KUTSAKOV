"""Configuration module"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Загружаем переменные окружения
try:
    load_dotenv(encoding='utf-8-sig')
except Exception:
    load_dotenv()


class Config:
    """Конфигурация подключения и путей"""
    
    # PostgreSQL подключение для DWH
    DB_HOST = os.getenv("DB_HOST", "localhost").strip()
    DB_PORT = os.getenv("DB_PORT", "5432").strip()
    DB_NAME = os.getenv("DB_NAME", "bank_dwh").strip()
    DB_USER = os.getenv("DB_USER", "postgres").strip()
    
    password = os.getenv("DB_PASSWORD", "")
    if password:
        DB_PASSWORD = password.strip().encode('utf-8').decode('ascii', errors='ignore')
    else:
        DB_PASSWORD = ""
    
    # Пути к директориям
    BASE_DIR = Path(__file__).parent.parent.resolve()
    DATA_DIR = BASE_DIR / 'data'
    ARCHIVE_DIR = BASE_DIR / 'archive'
    
    # Даты для обработки (формат DDMMYYYY)
    PROCESSING_DATES = ['01032021', '02032021', '03032021']
