"""Base ETL processor module"""

import shutil
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class BaseETLProcessor:
    """Базовый класс для ETL процессоров"""
    
    def __init__(self, db_manager, config):
        self.db = db_manager
        self.config = config
    
    def log_start(self, process_name: str, file_name: str, file_date: str) -> int:
        """Логирование начала процесса"""
        query = """
        INSERT INTO meta.meta_etl_logs
        (process_name, file_name, file_date, status, start_time)
        VALUES (%s, %s, %s, 'RUNNING', CURRENT_TIMESTAMP)
        RETURNING id;
        """
        result = self.db.execute_query(query, (process_name, file_name, file_date))
        return result[0][0] if result else None
    
    def log_end(self, log_id: int, records: int, status: str = 'SUCCESS', error: str = None):
        """Логирование завершения процесса"""
        query = """
        UPDATE meta.meta_etl_logs
        SET records_processed = %s, status = %s,
            error_message = %s, end_time = CURRENT_TIMESTAMP
        WHERE id = %s;
        """
        self.db.execute_ddl(query, (records, status, error, log_id))
    
    def archive_file(self, file_path: Path):
        """Перемещение файла в архив"""
        archive_path = self.config.ARCHIVE_DIR / f"{file_path.name}.backup"
        shutil.move(str(file_path), str(archive_path))
        logger.info(f"Файл перемещён в архив: {archive_path}")
