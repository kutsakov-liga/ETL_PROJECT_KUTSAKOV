"""DDL scripts module"""

DDL_SCRIPTS = {
    'stg_transactions': """
    CREATE TABLE IF NOT EXISTS staging.stg_transactions (
        trans_id VARCHAR(50),
        trans_date TIMESTAMP,
        amt DECIMAL(15, 2),
        card_num VARCHAR(50),
        oper_type VARCHAR(50),
        oper_result VARCHAR(50),
        terminal VARCHAR(50),
        file_date DATE,
        processed_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    'stg_terminals': """
    CREATE TABLE IF NOT EXISTS staging.stg_terminals (
        terminal_id VARCHAR(50),
        terminal_type VARCHAR(50),
        terminal_city VARCHAR(100),
        terminal_address VARCHAR(255),
        file_date DATE,
        processed_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    'stg_passport_blacklist': """
    CREATE TABLE IF NOT EXISTS staging.stg_passport_blacklist (
        passport_num VARCHAR(50),
        entry_dt DATE,
        file_date DATE,
        processed_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    'dwh_dim_terminals': """
    CREATE TABLE IF NOT EXISTS dwh.dwh_dim_terminals (
        terminal_id VARCHAR(50) PRIMARY KEY,
        terminal_type VARCHAR(50),
        terminal_city VARCHAR(100),
        terminal_address VARCHAR(255),
        create_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        update_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    'dwh_dim_cards': """
    CREATE TABLE IF NOT EXISTS dwh.dwh_dim_cards (
        card_num VARCHAR(50) PRIMARY KEY,
        account_num VARCHAR(50),
        create_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        update_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    'dwh_dim_accounts': """
    CREATE TABLE IF NOT EXISTS dwh.dwh_dim_accounts (
        account_num VARCHAR(50) PRIMARY KEY,
        valid_to DATE,
        client VARCHAR(50),
        create_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        update_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    'dwh_dim_clients': """
    CREATE TABLE IF NOT EXISTS dwh.dwh_dim_clients (
        client_id VARCHAR(50) PRIMARY KEY,
        last_name VARCHAR(100),
        first_name VARCHAR(100),
        patronymic VARCHAR(100),
        date_of_birth DATE,
        passport_num VARCHAR(50),
        passport_valid_to DATE,
        phone VARCHAR(50),
        create_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        update_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    'dwh_fact_transactions': """
    CREATE TABLE IF NOT EXISTS dwh.dwh_fact_transactions (
        trans_id VARCHAR(50) PRIMARY KEY,
        trans_date TIMESTAMP,
        card_num VARCHAR(50),
        oper_type VARCHAR(50),
        amt DECIMAL(15, 2),
        oper_result VARCHAR(50),
        terminal VARCHAR(50),
        create_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        update_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    'dwh_fact_passport_blacklist': """
    CREATE TABLE IF NOT EXISTS dwh.dwh_fact_passport_blacklist (
        passport_num VARCHAR(50),
        entry_dt DATE,
        file_date DATE,
        create_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (passport_num, entry_dt)
    );
    """,
    'rep_fraud': """
    CREATE TABLE IF NOT EXISTS rep.rep_fraud (
        event_dt TIMESTAMP,
        passport VARCHAR(50),
        fio VARCHAR(255),
        phone VARCHAR(50),
        event_type VARCHAR(255),
        report_dt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    'meta_etl_logs': """
    CREATE TABLE IF NOT EXISTS meta.meta_etl_logs (
        id SERIAL PRIMARY KEY,
        process_name VARCHAR(100),
        file_name VARCHAR(255),
        file_date DATE,
        records_processed INTEGER,
        status VARCHAR(50),
        error_message TEXT,
        start_time TIMESTAMP,
        end_time TIMESTAMP
    );
    """
}
