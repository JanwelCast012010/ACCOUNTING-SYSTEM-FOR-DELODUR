"""
Database Structure Check for DELODUR CORPORATION Accounting System
"""
import pymysql
from models_mysql import get_mysql_engine
from sqlalchemy import inspect

def check_database_structure():
    print("Checking Database Structure...")
    print("=" * 50)
    
    try:
        engine = get_mysql_engine()
        inspector = inspect(engine)
        
        # Get all tables
        tables = inspector.get_table_names()
        print(f"Tables in database: {len(tables)}")
        
        for table in tables:
            print(f"\n[TABLE] {table}")
            columns = inspector.get_columns(table)
            for col in columns:
                print(f"  - {col['name']}: {col['type']} {'(PK)' if col.get('primary_key') else ''}")
        
        # Check foreign keys
        print(f"\n[FOREIGN KEYS]")
        for table in tables:
            fks = inspector.get_foreign_keys(table)
            for fk in fks:
                print(f"  {table}.{fk['constrained_columns'][0]} -> {fk['referred_table']}.{fk['referred_columns'][0]}")
        
        print("\n" + "=" * 50)
        print("Database structure check completed!")
        
    except Exception as e:
        print(f"Error checking database: {e}")

if __name__ == "__main__":
    check_database_structure()
