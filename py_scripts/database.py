"""Database manager module"""

import logging
from typing import List, Tuple
import psycopg2
from psycopg2.extras import execute_values
from psycopg2 import OperationalError, InterfaceError
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Управление подключением к PostgreSQL"""
    
    def __init__(self, config):
        self.config = config
        self.conn_params = {
            'host': self.config.DB_HOST,
            'port': self.config.DB_PORT,
            'database': self.config.DB_NAME,
            'user': self.config.DB_USER,
            'password': self.config.DB_PASSWORD,
            'client_encoding': 'UTF8',
            'connect_timeout': 10
        }
        
        if self.config.DB_PASSWORD:
            logger.info("Пароль установлен (длина: {})".format(len(self.config.DB_PASSWORD)))
    
    @contextmanager
    def get_connection(self):
        """Контекстный менеджер для подключения"""
        conn = None
        try:
            conn = psycopg2.connect(**self.conn_params)
            conn.autocommit = False
            yield conn
            conn.commit()
        except Exception as e:
            if conn:
                conn.rollback()
            raise e
        finally:
            if conn:
                conn.close()
    
    def execute_query(self, query: str, params: tuple = None) -> List:
        """Выполнение SELECT запроса"""
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                return cur.fetchall()
    
    def execute_many(self, query: str, values: List[tuple]):
        """Массовая вставка данных с использованием execute_values"""
        if not values:
            return
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                execute_values(cur, query, values, page_size=1000)
    
    def execute_ddl(self, query: str, params: tuple = None):
        """Выполнение DDL операций (без возврата данных)"""
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
    
    def execute_update(self, query: str, params: tuple = None) -> int:
        """Выполнение UPDATE/DELETE запроса с возвратом количества строк"""
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                return cur.rowcount
    
    def test_connection(self) -> bool:
        """Тестовое подключение к БД"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1")
                    return True
        except Exception as e:
            logger.error(f"Тест подключения не удался: {e}")
            return False
