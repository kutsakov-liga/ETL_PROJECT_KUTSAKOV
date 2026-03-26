"""Main ETL process module"""

import re
import logging
from pathlib import Path
from typing import Dict

from .config import Config
from .database import DatabaseManager
from .ddl_scripts import DDL_SCRIPTS
from .transaction_processor import TransactionProcessor
from .terminal_processor import TerminalProcessor
from .passport_processor import PassportBlacklistProcessor
from .source_loader import SourceDataLoader
from .fraud_detector import FraudDetector

logger = logging.getLogger(__name__)


class ETLProcess:
    """Основной класс ETL процесса"""
    
    def __init__(self):
        self.config = Config()
        self.db = None
        self._initialized = False
        self._init_etl()
    
    def _init_etl(self):
        """Инициализация ETL процесса"""
        try:
            self._ensure_directories()
            self.db = DatabaseManager(self.config)
            if not self.db.test_connection():
                raise Exception("Не удалось подключиться к базе данных")
            self._init_database()
            self._initialized = True
            logger.info("ETL процесс инициализирован успешно")
        except Exception as e:
            logger.error(f"Ошибка инициализации ETL: {e}")
            raise
    
    def _ensure_directories(self):
        """Создание необходимых директорий"""
        self.config.ARCHIVE_DIR.mkdir(exist_ok=True)
        self.config.DATA_DIR.mkdir(exist_ok=True)
        logger.info("Директории проверены/созданы")
    
    def _init_database(self):
        """Инициализация структуры базы данных"""
        logger.info("Инициализация структуры БД...")
        
        schemas = ['staging', 'dwh', 'rep', 'meta', 'bank']
        for schema in schemas:
            self.db.execute_ddl(f"CREATE SCHEMA IF NOT EXISTS {schema};")
            logger.info(f"Схема {schema} создана/проверена")
        
        for table_name, ddl in DDL_SCRIPTS.items():
            self.db.execute_ddl(ddl)
            logger.info(f"Таблица {table_name} создана/проверена")
        
        self._create_bank_tables()
        logger.info("Инициализация БД завершена")
    
    def _create_bank_tables(self):
        """Создание таблиц исходной схемы BANK"""
        tables = {
            'cards': """
            CREATE TABLE IF NOT EXISTS bank.cards (
                card_num VARCHAR(128),
                account VARCHAR(128),
                create_dt DATE,
                update_dt DATE
            );
            """,
            'accounts': """
            CREATE TABLE IF NOT EXISTS bank.accounts (
                account VARCHAR(128),
                valid_to DATE,
                client VARCHAR(128),
                create_dt DATE,
                update_dt DATE
            );
            """,
            'clients': """
            CREATE TABLE IF NOT EXISTS bank.clients (
                client_id VARCHAR(128),
                last_name VARCHAR(128),
                first_name VARCHAR(128),
                patronymic VARCHAR(128),
                date_of_birth DATE,
                passport_num VARCHAR(128),
                passport_valid_to DATE,
                phone VARCHAR(128),
                create_dt DATE,
                update_dt DATE
            );
            """
        }
        for name, ddl in tables.items():
            self.db.execute_ddl(ddl)
            logger.info(f"Таблица bank.{name} создана/проверена")
    
    def _get_files_for_date(self, date_str: str) -> Dict[str, Path]:
        """Получение файлов для конкретной даты"""
        files = {}
        trans_file = self.config.DATA_DIR / f'transactions_{date_str}.csv'
        if trans_file.exists():
            files['transactions'] = trans_file
        term_file = self.config.DATA_DIR / f'terminals_{date_str}.xlsx'
        if term_file.exists():
            files['terminals'] = term_file
        pass_file = self.config.DATA_DIR / f'passport_blacklist_{date_str}.xlsx'
        if pass_file.exists():
            files['passport_blacklist'] = pass_file
        return files
    
    def _parse_date(self, date_str: str) -> str:
        """Парсинг даты из формата DDMMYYYY в YYYY-MM-DD"""
        return f"{date_str[4:8]}-{date_str[2:4]}-{date_str[0:2]}"
    
    def run_etl_for_date(self, date_str: str):
        """Запуск ETL для конкретной даты"""
        logger.info(f"{'='*50}")
        logger.info(f"Начало ETL для даты: {date_str}")
        logger.info(f"{'='*50}")
        
        files = self._get_files_for_date(date_str)
        iso_date = self._parse_date(date_str)
        
        if not files:
            logger.warning(f"Файлы для даты {date_str} не найдены")
            return
        
        if 'transactions' in files:
            processor = TransactionProcessor(self.db, self.config)
            processor.process_file(files['transactions'], iso_date)
        
        if 'terminals' in files:
            processor = TerminalProcessor(self.db, self.config)
            processor.process_file(files['terminals'], iso_date)
        
        if 'passport_blacklist' in files:
            processor = PassportBlacklistProcessor(self.db, self.config)
            processor.process_file(files['passport_blacklist'], iso_date)
        
        detector = FraudDetector(self.db)
        detector.detect_all(iso_date)
        
        logger.info(f"ETL для даты {date_str} завершён успешно")
    
    def run_full_etl(self):
        """Полный ETL процесс для всех дат"""
        if not self._initialized:
            logger.error("ETL процесс не инициализирован")
            return
        
        logger.info("ЗАПУСК ПОЛНОГО ETL ПРОЦЕССА")
        logger.info(f"Обрабатываемые даты: {self.config.PROCESSING_DATES}")
        
        source_loader = SourceDataLoader(self.db)
        source_loader.load_all()
        
        for date_str in self.config.PROCESSING_DATES:
            try:
                self.run_etl_for_date(date_str)
            except Exception as e:
                logger.error(f"Ошибка обработки даты {date_str}: {e}")
                continue
        
        logger.info("ПОЛНЫЙ ETL ПРОЦЕСС ЗАВЕРШЁН")
        self._print_summary()
    
    def _print_summary(self):
        """Вывод итоговой статистики"""
        logger.info(f"{'='*50}")
        logger.info("ИТОГОВАЯ СТАТИСТИКА")
        logger.info(f"{'='*50}")
        
        queries = {
            'Транзакции в DWH': 'SELECT COUNT(*) FROM dwh.dwh_fact_transactions',
            'Терминалы в DWH': 'SELECT COUNT(*) FROM dwh.dwh_dim_terminals',
            'Карты в DWH': 'SELECT COUNT(*) FROM dwh.dwh_dim_cards',
            'Счета в DWH': 'SELECT COUNT(*) FROM dwh.dwh_dim_accounts',
            'Клиенты в DWH': 'SELECT COUNT(*) FROM dwh.dwh_dim_clients',
            'Паспорта в чёрном списке': 'SELECT COUNT(*) FROM dwh.dwh_fact_passport_blacklist',
            'Случаи мошенничества': 'SELECT COUNT(*) FROM rep.rep_fraud'
        }
        
        for name, query in queries.items():
            try:
                result = self.db.execute_query(query)
                logger.info(f"{name}: {result[0][0]}")
            except Exception as e:
                logger.error(f"Ошибка получения статистики {name}: {e}")
        
        try:
            results = self.db.execute_query("SELECT event_type, COUNT(*) FROM rep.rep_fraud GROUP BY event_type")
            if results:
                logger.info("\nТипы мошенничества:")
                for row in results:
                    logger.info(f"  - {row[0]}: {row[1]}")
        except Exception as e:
            logger.error(f"Ошибка получения статистики по типам: {e}")
