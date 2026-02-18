"""
Migration script to add 'code' column to customers table
"""
from models_mysql import get_mysql_engine
from sqlalchemy import text

def migrate():
    engine = get_mysql_engine()
    conn = engine.connect()
    
    try:
        # Check if column already exists
        result = conn.execute(text("""
            SELECT COUNT(*) as count 
            FROM information_schema.COLUMNS 
            WHERE TABLE_SCHEMA = DATABASE()
            AND TABLE_NAME = 'customers' 
            AND COLUMN_NAME = 'code'
        """))
        
        exists = result.fetchone()[0] > 0
        
        if not exists:
            print("Adding 'code' column to customers table...")
            # Add the column (nullable first)
            conn.execute(text("""
                ALTER TABLE customers 
                ADD COLUMN code VARCHAR(50) NULL 
                AFTER id
            """))
            
            conn.commit()
            print("SUCCESS: Column 'code' added successfully!")
            
            # Try to add unique constraint (may fail if duplicate NULLs exist)
            try:
                conn.execute(text("""
                    ALTER TABLE customers 
                    ADD UNIQUE INDEX unique_code (code)
                """))
                conn.commit()
                print("SUCCESS: Unique constraint added to 'code' column!")
            except Exception as unique_error:
                print(f"Note: Could not add unique constraint: {unique_error}")
                print("This is okay if there are existing NULL values.")
        else:
            print("Column 'code' already exists. Skipping migration.")
            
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
