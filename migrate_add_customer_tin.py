"""
Migration script to add 'tin' (Tax Identification Number) column to customers table.
Run once to update existing databases.
"""
import os

def migrate_sqlite():
    """Add code and tin columns to SQLite customers table if missing."""
    from models import get_session, engine
    from sqlalchemy import text
    session = get_session(engine)
    try:
        for col, col_type in [('code', 'VARCHAR(50)'), ('tin', 'VARCHAR(50)')]:
            try:
                session.execute(text(f"ALTER TABLE customers ADD COLUMN {col} {col_type}"))
                session.commit()
                print(f"SQLite: Column '{col}' added to customers.")
            except Exception as e:
                if "duplicate column name" in str(e).lower() or "already exists" in str(e).lower():
                    print(f"SQLite: Column '{col}' already exists. Skipping.")
                else:
                    session.rollback()
                    raise
    finally:
        session.close()

def migrate_mysql():
    """Add tin column to MySQL customers table."""
    try:
        from models_mysql import get_mysql_engine
        from sqlalchemy import text
        engine = get_mysql_engine()
        conn = engine.connect()
        try:
            conn.execute(text("""
                ALTER TABLE customers
                ADD COLUMN tin VARCHAR(50) NULL
                AFTER name
            """))
            conn.commit()
            print("MySQL: Column 'tin' added to customers.")
        except Exception as e:
            if "duplicate column" in str(e).lower():
                print("MySQL: Column 'tin' already exists. Skipping.")
            else:
                conn.rollback()
                raise
        finally:
            conn.close()
    except ImportError:
        print("MySQL migration skipped (models_mysql not used).")

if __name__ == "__main__":
    # Try SQLite first (default app)
    db_url = os.environ.get("DATABASE_URL", "")
    if "mysql" in db_url.lower() or "mariadb" in db_url.lower():
        migrate_mysql()
    else:
        migrate_sqlite()
