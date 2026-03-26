"""Passport blacklist processor module"""

import pandas as pd
import logging
from .base_processor import BaseETLProcessor

logger = logging.getLogger(__name__)


class PassportBlacklistProcessor(BaseETLProcessor):
    """Обработчик чёрного списка паспортов"""
    
    def process_file(self, file_path, file_date: str) -> int:
        """Обработка файла чёрного списка"""
        log_id = self.log_start('PASSPORT_BLACKLIST', file_path.name, file_date)
        try:
            df = pd.read_excel(file_path)
            logger.info(f"Загружено {len(df)} записей из {file_path.name}")
            df = self._clean_data(df)
            self._load_to_staging(df, file_date)
            records_loaded = self._load_to_dwh(df, file_date)
            self.log_end(log_id, records_loaded)
            self.archive_file(file_path)
            return records_loaded
        except Exception as e:
            self.log_end(log_id, 0, 'ERROR', str(e))
            logger.error(f"Ошибка обработки {file_path.name}: {e}")
            raise
    
    def _clean_data(self, df):
        """Очистка данных"""
        if 'date' in df.columns:
            df = df.rename(columns={'date': 'entry_dt'})
        if 'passport' in df.columns:
            df = df.rename(columns={'passport': 'passport_num'})
        
        if 'entry_dt' not in df.columns or 'passport_num' not in df.columns:
            raise ValueError(f"Отсутствуют обязательные колонки. Найдены: {list(df.columns)}")
        
        df['entry_dt'] = pd.to_datetime(df['entry_dt'], format='%d.%m.%Y').dt.date
        df['passport_num'] = df['passport_num'].astype(str).str.replace(' ', '')
        
        return df
    
    def _load_to_staging(self, df, file_date: str):
        """Загрузка в staging таблицу"""
        self.db.execute_ddl("DELETE FROM staging.stg_passport_blacklist WHERE file_date = %s;", (file_date,))
        
        values = [(row.passport_num, row.entry_dt, file_date) for row in df.itertuples()]
        
        if values:
            self.db.execute_many("""
                INSERT INTO staging.stg_passport_blacklist
                (passport_num, entry_dt, file_date)
                VALUES %s;
            """, values)
        logger.info(f"Загружено {len(values)} записей в staging.stg_passport_blacklist")
    
    def _load_to_dwh(self, df, file_date: str) -> int:
        """Загрузка в DWH (накапливаемый список)"""
        values = [(row.passport_num, row.entry_dt) for row in df.itertuples()]
        
        if values:
            self.db.execute_many("""
                INSERT INTO dwh.dwh_fact_passport_blacklist
                (passport_num, entry_dt)
                VALUES %s
                ON CONFLICT (passport_num, entry_dt) DO NOTHING;
            """, values)
        logger.info(f"Загружено {len(values)} записей в dwh.dwh_fact_passport_blacklist")
        return len(values)
