"""Fraud detection module"""

import logging

logger = logging.getLogger(__name__)


class FraudDetector:
    """Детектор мошеннических операций"""
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    def detect_all(self, report_date: str):
        """Запуск всех проверок на мошенничество"""
        logger.info(f"Начало детекции мошенничества за {report_date}")
        self._clear_previous_report(report_date)
        self._add_unique_constraint()
        self._detect_expired_or_blocked_passport(report_date)
        self._detect_invalid_account(report_date)
        self._detect_multiple_cities_one_hour(report_date)
        self._detect_amount_guessing(report_date)
        logger.info(f"Детекция мошенничества завершена за {report_date}")
    
    def _add_unique_constraint(self):
        """Добавление уникального ограничения для rep_fraud"""
        try:
            self.db.execute_ddl("""
                DO $$ 
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM pg_constraint 
                        WHERE conname = 'rep_fraud_pkey' 
                        AND conrelid = 'rep.rep_fraud'::regclass
                    ) THEN
                        ALTER TABLE rep.rep_fraud ADD CONSTRAINT rep_fraud_pkey 
                        PRIMARY KEY (event_dt, passport, event_type);
                    END IF;
                END $$;
            """)
        except Exception as e:
            logger.warning(f"Не удалось добавить PRIMARY KEY: {e}")
    
    def _clear_previous_report(self, report_date: str):
        """Очистка предыдущего отчёта за дату"""
        count = self.db.execute_update("DELETE FROM rep.rep_fraud WHERE report_dt::date = %s::date;", (report_date,))
        logger.info(f"Очищен предыдущий отчёт за {report_date}, удалено {count} записей")
    
    def _detect_expired_or_blocked_passport(self, report_date: str):
        """Проверка 1: Операции при просроченном или заблокированном паспорте"""
        query = """
        INSERT INTO rep.rep_fraud (event_dt, passport, fio, phone, event_type, report_dt)
        SELECT DISTINCT
            t.trans_date as event_dt,
            c.passport_num as passport,
            c.last_name || ' ' || c.first_name || ' ' || COALESCE(c.patronymic, '') as fio,
            c.phone,
            'Операция при просроченном/заблокированном паспорте' as event_type,
            CURRENT_TIMESTAMP as report_dt
        FROM dwh.dwh_fact_transactions t
        JOIN dwh.dwh_dim_cards ca ON t.card_num = ca.card_num
        JOIN dwh.dwh_dim_accounts a ON ca.account_num = a.account_num
        JOIN dwh.dwh_dim_clients c ON a.client = c.client_id
        LEFT JOIN dwh.dwh_fact_passport_blacklist bl ON c.passport_num = bl.passport_num
        WHERE t.trans_date::date = %s::date
          AND (c.passport_valid_to < t.trans_date::date OR bl.passport_num IS NOT NULL)
        ON CONFLICT (event_dt, passport, event_type) DO NOTHING;
        """
        count = self.db.execute_update(query, (report_date,))
        logger.info(f"Найдено {count} случаев просроченных/заблокированных паспортов")
    
    def _detect_invalid_account(self, report_date: str):
        """Проверка 2: Операции при недействующем договоре"""
        query = """
        INSERT INTO rep.rep_fraud (event_dt, passport, fio, phone, event_type, report_dt)
        SELECT DISTINCT
            t.trans_date as event_dt,
            c.passport_num as passport,
            c.last_name || ' ' || c.first_name || ' ' || COALESCE(c.patronymic, '') as fio,
            c.phone,
            'Операция при недействующем договоре' as event_type,
            CURRENT_TIMESTAMP as report_dt
        FROM dwh.dwh_fact_transactions t
        JOIN dwh.dwh_dim_cards ca ON t.card_num = ca.card_num
        JOIN dwh.dwh_dim_accounts a ON ca.account_num = a.account_num
        JOIN dwh.dwh_dim_clients c ON a.client = c.client_id
        WHERE t.trans_date::date = %s::date AND a.valid_to < t.trans_date::date
        ON CONFLICT (event_dt, passport, event_type) DO NOTHING;
        """
        count = self.db.execute_update(query, (report_date,))
        logger.info(f"Найдено {count} случаев недействующих договоров")
    
    def _detect_multiple_cities_one_hour(self, report_date: str):
        """Проверка 3: Операции в разных городах в течение часа"""
        query = """
        INSERT INTO rep.rep_fraud (event_dt, passport, fio, phone, event_type, report_dt)
        WITH transactions_with_cities AS (
            SELECT DISTINCT
                t.trans_id, t.trans_date, ter.terminal_city,
                c.passport_num,
                c.last_name || ' ' || c.first_name || ' ' || COALESCE(c.patronymic, '') as fio,
                c.phone, c.client_id
            FROM dwh.dwh_fact_transactions t
            JOIN dwh.dwh_dim_terminals ter ON t.terminal = ter.terminal_id
            JOIN dwh.dwh_dim_cards ca ON t.card_num = ca.card_num
            JOIN dwh.dwh_dim_accounts a ON ca.account_num = a.account_num
            JOIN dwh.dwh_dim_clients c ON a.client = c.client_id
            WHERE t.trans_date::date = %s::date AND t.oper_result = 'SUCCESS'
        ),
        pairs AS (
            SELECT t1.client_id, t1.passport_num, t1.fio, t1.phone, t1.trans_date as event_dt
            FROM transactions_with_cities t1
            JOIN transactions_with_cities t2 ON t1.client_id = t2.client_id
                AND t1.trans_id < t2.trans_id
                AND t1.terminal_city != t2.terminal_city
                AND ABS(EXTRACT(EPOCH FROM (t1.trans_date - t2.trans_date))) <= 3600
        )
        SELECT DISTINCT event_dt, passport_num, fio, phone, 
               'Операции в разных городах в течение часа' as event_type, CURRENT_TIMESTAMP
        FROM pairs
        ON CONFLICT (event_dt, passport, event_type) DO NOTHING;
        """
        count = self.db.execute_update(query, (report_date,))
        logger.info(f"Найдено {count} случаев операций в разных городах за час")
    
    def _detect_amount_guessing(self, report_date: str):
        """Проверка 4: Подбор суммы"""
        query = """
        INSERT INTO rep.rep_fraud (event_dt, passport, fio, phone, event_type, report_dt)
        WITH transaction_chain AS (
            SELECT 
                t.trans_date,
                t.amt,
                t.oper_result,
                c.passport_num,
                c.last_name || ' ' || c.first_name || ' ' || COALESCE(c.patronymic, '') as fio,
                c.phone,
                c.client_id,
                LAG(t.amt) OVER (PARTITION BY c.client_id ORDER BY t.trans_date) as prev_amt,
                LAG(t.oper_result) OVER (PARTITION BY c.client_id ORDER BY t.trans_date) as prev_result,
                LAG(t.trans_date) OVER (PARTITION BY c.client_id ORDER BY t.trans_date) as prev_date
            FROM dwh.dwh_fact_transactions t
            JOIN dwh.dwh_dim_cards ca ON t.card_num = ca.card_num
            JOIN dwh.dwh_dim_accounts a ON ca.account_num = a.account_num
            JOIN dwh.dwh_dim_clients c ON a.client = c.client_id
            WHERE t.trans_date::date = %s::date 
              AND t.oper_type IN ('WITHDRAW', 'PAYMENT')
        )
        SELECT DISTINCT
            trans_date as event_dt,
            passport_num as passport,
            fio,
            phone,
            'Подбор суммы (более 3 операций за 20 минут)' as event_type,
            CURRENT_TIMESTAMP as report_dt
        FROM transaction_chain
        WHERE amt < prev_amt 
          AND prev_result = 'REJECT'
          AND EXTRACT(EPOCH FROM (trans_date - prev_date)) <= 1200
        ON CONFLICT (event_dt, passport, event_type) DO NOTHING;
        """
        count = self.db.execute_update(query, (report_date,))
        logger.info(f"Найдено {count} случаев подбора суммы")
