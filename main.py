#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
ETL-проект для обработки банковских данных
Обработка данных за 3 дня: 01.03.2021, 02.03.2021, 03.03.2021
"""

import sys
import logging
from pathlib import Path

# Добавляем py_scripts в путь
sys.path.insert(0, str(Path(__file__).parent / 'py_scripts'))

from py_scripts import ETLProcess


def setup_logging():
    """Настройка логирования"""
    log_format = '%(asctime)s - %(levelname)s - %(message)s'
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)
    
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        handlers=[
            logging.FileHandler('etl.log', encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)


if __name__ == '__main__':
    logger = setup_logging()
    
    try:
        env_file = Path('.env')
        if env_file.exists():
            logger.info("Найден файл .env, загружаем переменные...")
        else:
            logger.warning("Файл .env не найден, используются значения по умолчанию")
        
        etl = ETLProcess()
        etl.run_full_etl()
        
    except Exception as e:
        logger.critical(f"Критическая ошибка ETL процесса: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
