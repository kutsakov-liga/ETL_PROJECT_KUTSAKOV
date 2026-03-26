"""Source data loader module"""

import logging

logger = logging.getLogger(__name__)


class SourceDataLoader:
    """Загрузка данных из исходной схемы BANK в DWH"""
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    def load_all(self):
        """Загрузка всех справочных данных"""
        logger.info("Начало загрузки данных из исходной схемы BANK")
        
        try:
            cards_count = self.db.execute_query("SELECT COUNT(*) FROM bank.cards;")[0][0]
            accounts_count = self.db.execute_query("SELECT COUNT(*) FROM bank.accounts;")[0][0]
            clients_count = self.db.execute_query("SELECT COUNT(*) FROM bank.clients;")[0][0]
            
            logger.info(f"Найдено карт в BANK: {cards_count}")
            logger.info(f"Найдено счетов в BANK: {accounts_count}")
            logger.info(f"Найдено клиентов в BANK: {clients_count}")
            
            if cards_count == 0:
                logger.warning("Таблицы BANK пусты! Загрузите данные через DBeaver из файла ddl_dml.sql")
                return
                
        except Exception as e:
            logger.error(f"Ошибка при обращении к BANK: {e}")
            logger.info("Убедитесь, что данные загружены в схему bank через DBeaver")
            return
        
        self.load_dim_cards()
        self.load_dim_accounts()
        self.load_dim_clients()
        logger.info("Загрузка данных из BANK завершена")
    
    def load_dim_cards(self):
        """Загрузка данных о картах"""
        query = """
        INSERT INTO dwh.dwh_dim_cards (card_num, account_num, create_dt, update_dt)
        SELECT DISTINCT
            REPLACE(card_num, ' ', '') as card_num,
            account as account_num,
            CURRENT_TIMESTAMP as create_dt,
            CURRENT_TIMESTAMP as update_dt
        FROM bank.cards
        ON CONFLICT (card_num) DO UPDATE SET
            account_num = EXCLUDED.account_num,
            update_dt = CURRENT_TIMESTAMP;
        """
        count = self.db.execute_update(query)
        logger.info(f"Загружено/обновлено {count} записей в dwh.dwh_dim_cards")
    
    def load_dim_accounts(self):
        """Загрузка данных о счетах"""
        query = """
        INSERT INTO dwh.dwh_dim_accounts (account_num, valid_to, client, create_dt, update_dt)
        SELECT DISTINCT
            account as account_num,
            valid_to,
            client,
            CURRENT_TIMESTAMP as create_dt,
            CURRENT_TIMESTAMP as update_dt
        FROM bank.accounts
        ON CONFLICT (account_num) DO UPDATE SET
            valid_to = EXCLUDED.valid_to,
            client = EXCLUDED.client,
            update_dt = CURRENT_TIMESTAMP;
        """
        count = self.db.execute_update(query)
        logger.info(f"Загружено/обновлено {count} записей в dwh.dwh_dim_accounts")
    
    def load_dim_clients(self):
        """Загрузка данных о клиентах"""
        query = """
        INSERT INTO dwh.dwh_dim_clients (
            client_id, last_name, first_name, patronymic, 
            date_of_birth, passport_num, passport_valid_to, phone,
            create_dt, update_dt
        )
        SELECT DISTINCT
            client_id,
            last_name,
            first_name,
            patronymic,
            date_of_birth,
            REPLACE(passport_num, ' ', '') as passport_num,
            passport_valid_to,
            REPLACE(phone, ' ', '') as phone,
            CURRENT_TIMESTAMP as create_dt,
            CURRENT_TIMESTAMP as update_dt
        FROM bank.clients
        ON CONFLICT (client_id) DO UPDATE SET
            last_name = EXCLUDED.last_name,
            first_name = EXCLUDED.first_name,
            patronymic = EXCLUDED.patronymic,
            date_of_birth = EXCLUDED.date_of_birth,
            passport_num = EXCLUDED.passport_num,
            passport_valid_to = EXCLUDED.passport_valid_to,
            phone = EXCLUDED.phone,
            update_dt = CURRENT_TIMESTAMP;
        """
        count = self.db.execute_update(query)
        logger.info(f"Загружено/обновлено {count} записей в dwh.dwh_dim_clients")
