"""
One-time migration: change customers unique constraint from global (code) to per-company (company_id, code).
Fixes: Duplicate entry '...' for key 'customers.unique_code' when using same payor/payee code in different companies.
Run: python migrate_customer_code_per_company.py
"""
from models_mysql import get_mysql_engine
from sqlalchemy import inspect, text


def migrate():
    engine = get_mysql_engine()
    inspector = inspect(engine)
    if 'customers' not in inspector.get_table_names():
        print("customers table not found. Skipping.")
        return
    indexes = inspector.get_indexes('customers')
    # Drop old unique on code only
    for idx in indexes:
        if idx.get('unique') and (idx.get('column_names') or []) == ['code']:
            name = idx.get('name') or 'unique_code'
            with engine.connect() as conn:
                conn.execute(text(f"ALTER TABLE customers DROP INDEX `{name}`"))
                conn.commit()
            print(f"Dropped unique index on customers.code: {name}")
            break
    # Add composite unique (company_id, code)
    inspector = inspect(engine)
    indexes_after = inspector.get_indexes('customers')
    has_composite = any(
        (idx.get('column_names') or []) == ['company_id', 'code']
        for idx in indexes_after
    )
    if not has_composite:
        with engine.connect() as conn:
            conn.execute(text(
                "ALTER TABLE customers ADD UNIQUE KEY uq_customer_company_code (company_id, code)"
            ))
            conn.commit()
        print("Added composite unique uq_customer_company_code (company_id, code)")
    else:
        print("Composite unique uq_customer_company_code already present.")
    print("Done. Same payor/payee code can now be used in different companies.")


if __name__ == "__main__":
    migrate()
