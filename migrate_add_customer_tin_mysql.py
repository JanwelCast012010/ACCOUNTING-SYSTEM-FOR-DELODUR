"""
Migration script to add 'tin' (Tax Identification Number) column to MySQL customers table.
Run this once to fix: Unknown column 'customers.tin' in 'field list'

Usage: python migrate_add_customer_tin_mysql.py
"""
from models_mysql import get_mysql_engine
from sqlalchemy import text

def migrate():
    engine = get_mysql_engine()
    conn = engine.connect()
    
    try:
        # Check if tin column already exists
        result = conn.execute(text("""
            SELECT COUNT(*) as count 
            FROM information_schema.COLUMNS 
            WHERE TABLE_SCHEMA = DATABASE()
            AND TABLE_NAME = 'customers' 
            AND COLUMN_NAME = 'tin'
        """))
        exists = result.fetchone()[0] > 0
        
        if not exists:
            print("Adding 'tin' column to customers table...")
            conn.execute(text("""
                ALTER TABLE customers 
                ADD COLUMN tin VARCHAR(50) NULL 
                AFTER name
            """))
            conn.commit()
            print("SUCCESS: Column 'tin' added to customers!")
        else:
            print("Column 'tin' already exists. Skipping.")
            
    except Exception as e:
        conn.rollback()
        print(f"Error during migration: {e}")
        import traceback
        traceback.print_exc()
        raise
    finally:
        conn.close()

if __name__ == "__main__":
    migrate()
