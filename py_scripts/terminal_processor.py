"""Terminal processor module"""

import pandas as pd
import logging
from .base_processor import BaseETLProcessor

logger = logging.getLogger(__name__)


class TerminalProcessor(BaseETLProcessor):
    """Обработчик терминалов"""
    
    def process_file(self, file_path, file_date: str) -> int:
        """Обработка файла терминалов"""
        log_id = self.log_start('TERMINALS', file_path.name, file_date)
        try:
            df = pd.read_excel(file_path)
            logger.info(f"Загружено {len(df)} терминалов из {file_path.name}")
            df = self._clean_data(df)
            self._load_to_staging(df, file_date)
            records_loaded = self._load_to_dwh(df)
            self.log_end(log_id, records_loaded)
            self.archive_file(file_path)
            return records_loaded
        except Exception as e:
            self.log_end(log_id, 0, 'ERROR', str(e))
            logger.error(f"Ошибка обработки {file_path.name}: {e}")
            raise
    
    def _clean_data(self, df):
        """Очистка данных"""
        required_cols = ['terminal_id', 'terminal_type', 'terminal_city', 'terminal_address']
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"Отсутствует обязательная колонка: {col}")
        for col in df.columns:
            if df[col].dtype == 'object':
                df[col] = df[col].str.strip()
        return df
    
    def _load_to_staging(self, df, file_date: str):
        """Загрузка в staging"""
        self.db.execute_ddl("DELETE FROM staging.stg_terminals WHERE file_date = %s;", (file_date,))
        values = [(row.terminal_id, row.terminal_type, row.terminal_city, row.terminal_address, file_date)
                  for row in df.itertuples()]
        if values:
            self.db.execute_many("""
                INSERT INTO staging.stg_terminals
                (terminal_id, terminal_type, terminal_city, terminal_address, file_date)
                VALUES %s;
            """, values)
        logger.info(f"Загружено {len(values)} записей в staging.stg_terminals")
    
    def _load_to_dwh(self, df) -> int:
        """Загрузка в DWH (SCD1)"""
        values = [(row.terminal_id, row.terminal_type, row.terminal_city, row.terminal_address)
                  for row in df.itertuples()]
        if values:
            self.db.execute_many("""
                INSERT INTO dwh.dwh_dim_terminals
                (terminal_id, terminal_type, terminal_city, terminal_address)
                VALUES %s
                ON CONFLICT (terminal_id) DO UPDATE SET
                    terminal_type = EXCLUDED.terminal_type,
                    terminal_city = EXCLUDED.terminal_city,
                    terminal_address = EXCLUDED.terminal_address,
                    update_dt = CURRENT_TIMESTAMP;
            """, values)
        logger.info(f"Загружено/обновлено {len(values)} записей в dwh.dwh_dim_terminals")
        return len(values)
