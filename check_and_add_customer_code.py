"""
Check and add code column to customers table
"""
from models_mysql import get_mysql_engine
from sqlalchemy import text, inspect

def check_and_add_column():
    engine = get_mysql_engine()
    inspector = inspect(engine)
    
    # Get columns from customers table
    columns = [col['name'] for col in inspector.get_columns('customers')]
    print(f"Current columns in customers table: {columns}")
    
    if 'code' not in columns:
        print("Adding 'code' column...")
        conn = engine.connect()
        try:
            conn.execute(text("""
                ALTER TABLE customers 
                ADD COLUMN code VARCHAR(50) NULL 
                AFTER id
            """))
            conn.commit()
            print("SUCCESS: Column added!")
            
            # Try to add unique constraint
            try:
                conn.execute(text("""
                    CREATE UNIQUE INDEX unique_code ON customers(code)
                """))
                conn.commit()
                print("SUCCESS: Unique index added!")
            except Exception as e:
                print(f"Note: Unique constraint skipped: {e}")
        except Exception as e:
            conn.rollback()
            print(f"Error: {e}")
        finally:
            conn.close()
    else:
        print("Column 'code' already exists in customers table.")

if __name__ == "__main__":
    check_and_add_column()
