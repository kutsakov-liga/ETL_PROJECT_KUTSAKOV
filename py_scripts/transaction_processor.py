"""Transaction processor module"""

import pandas as pd
import logging
from .base_processor import BaseETLProcessor

logger = logging.getLogger(__name__)


class TransactionProcessor(BaseETLProcessor):
    """Обработчик транзакций"""
    
    def process_file(self, file_path, file_date: str) -> int:
        """Обработка файла транзакций"""
        log_id = self.log_start('TRANSACTIONS', file_path.name, file_date)
        try:
            df = pd.read_csv(file_path, sep=';', encoding='utf-8')
            logger.info(f"Загружено {len(df)} транзакций из {file_path.name}")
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
        """Очистка и преобразование данных"""
        required_cols = ['transaction_id', 'transaction_date', 'amount', 'card_num',
                         'oper_type', 'oper_result', 'terminal']
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"Отсутствует обязательная колонка: {col}")
        
        df['trans_date'] = pd.to_datetime(df['transaction_date'], format='%Y-%m-%d %H:%M:%S')
        df['amt'] = df['amount'].astype(str).str.replace(',', '.').astype(float)
        df['card_num'] = df['card_num'].astype(str).str.replace(' ', '')
        df = df.rename(columns={
            'transaction_id': 'trans_id',
            'oper_type': 'oper_type',
            'oper_result': 'oper_result',
            'terminal': 'terminal'
        })
        df = df[['trans_id', 'trans_date', 'amt', 'card_num', 'oper_type', 'oper_result', 'terminal']]
        return df
    
    def _load_to_staging(self, df, file_date: str):
        """Загрузка в staging таблицу"""
        self.db.execute_ddl("DELETE FROM staging.stg_transactions WHERE file_date = %s;", (file_date,))
        values = [(row.trans_id, row.trans_date, row.amt, row.card_num,
                   row.oper_type, row.oper_result, row.terminal, file_date)
                  for row in df.itertuples()]
        if values:
            self.db.execute_many("""
                INSERT INTO staging.stg_transactions
                (trans_id, trans_date, amt, card_num, oper_type, oper_result, terminal, file_date)
                VALUES %s;
            """, values)
        logger.info(f"Загружено {len(values)} записей в staging.stg_transactions")
    
    def _load_to_dwh(self, df) -> int:
        """Загрузка в DWH с SCD1 логикой"""
        values = [(row.trans_id, row.trans_date, row.card_num, row.oper_type,
                   row.amt, row.oper_result, row.terminal) for row in df.itertuples()]
        if values:
            self.db.execute_many("""
                INSERT INTO dwh.dwh_fact_transactions
                (trans_id, trans_date, card_num, oper_type, amt, oper_result, terminal)
                VALUES %s
                ON CONFLICT (trans_id) DO UPDATE SET
                    trans_date = EXCLUDED.trans_date,
                    card_num = EXCLUDED.card_num,
                    oper_type = EXCLUDED.oper_type,
                    amt = EXCLUDED.amt,
                    oper_result = EXCLUDED.oper_result,
                    terminal = EXCLUDED.terminal,
                    update_dt = CURRENT_TIMESTAMP;
            """, values)
        logger.info(f"Загружено/обновлено {len(values)} записей в dwh.dwh_fact_transactions")
        return len(values)
