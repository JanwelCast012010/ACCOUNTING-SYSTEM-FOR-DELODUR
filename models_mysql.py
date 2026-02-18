"""
Full Accounting System - MySQL Database Models
Enhanced with voucher fields and proper MySQL configuration
"""
from datetime import datetime, date, timedelta
from sqlalchemy import create_engine, Column, Integer, String, Float, Date, ForeignKey, DateTime, Boolean, Text, DECIMAL, Table, UniqueConstraint, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import pymysql

Base = declarative_base()


class Company(Base):
    """Companies - each has independent accounting data"""
    __tablename__ = 'companies'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    address = Column(String(500), nullable=True)
    tin = Column(String(50), nullable=True)
    zip_code = Column(String(20), nullable=True)
    authorized_representative = Column(String(255), nullable=True)
    authorized_representative_position = Column(String(255), nullable=True)
    authorized_representative_tin = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<Company(id={self.id}, name='{self.name}')>"


class Account(Base):
    """Chart of Accounts"""
    __tablename__ = 'accounts'
    
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey('companies.id'), nullable=True)  # NULL = legacy, treat as 1
    account_code = Column(String(20), nullable=False)
    name = Column(String(255), nullable=False)
    type = Column(String(20), nullable=False)  # Asset, Liability, Equity, Income, Expense
    parent_id = Column(Integer, ForeignKey('accounts.id'), nullable=True)
    balance = Column(DECIMAL(15,2), default=0.00)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    company = relationship('Company', backref='accounts')
    debit_postings = relationship('Posting', foreign_keys='Posting.debit_account_id', back_populates='debit_account')
    credit_postings = relationship('Posting', foreign_keys='Posting.credit_account_id', back_populates='credit_account')
    parent = relationship('Account', remote_side=[id], backref='children')
    
    __table_args__ = (
        UniqueConstraint('company_id', 'account_code', name='uq_account_company_code'),
        Index('ix_accounts_company_type', 'company_id', 'type'),
    )
    
    def __repr__(self):
        return f"<Account(code='{self.account_code}', name='{self.name}', type='{self.type}')>"


class Transaction(Base):
    """General Ledger Transactions"""
    __tablename__ = 'transactions'
    
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey('companies.id'), nullable=True)  # NULL = legacy, treat as 1
    date = Column(Date, nullable=False, default=datetime.utcnow)
    description = Column(Text, nullable=False)
    reference = Column(String(100), nullable=True)
    transaction_type = Column(String(20), default='Journal')  # Journal, Sale, Purchase, Payment, Receipt
    document_type = Column(String(10), nullable=True)  # CV, OR, PO, JV - for Books of Accounts
    
    # Voucher specific fields
    payable_name = Column(String(255), nullable=True)
    check_number = Column(String(50), nullable=True)
    amount_in_words = Column(Text, nullable=True)
    figures = Column(DECIMAL(15,2), nullable=True)
    
    created_by = Column(String(100), default='System')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    company = relationship('Company', backref='transactions')
    postings = relationship('Posting', back_populates='transaction', cascade='all, delete-orphan')
    
    __table_args__ = (Index('ix_transactions_company_date', 'company_id', 'date'),)

    def __repr__(self):
        return f"<Transaction(id={self.id}, date='{self.date}', description='{self.description}')>"


class Posting(Base):
    """Individual postings within transactions"""
    __tablename__ = 'postings'
    
    id = Column(Integer, primary_key=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False)
    debit_account_id = Column(Integer, ForeignKey('accounts.id'), nullable=True)
    credit_account_id = Column(Integer, ForeignKey('accounts.id'), nullable=True)
    amount = Column(DECIMAL(15,2), nullable=False)
    subsidiary = Column(String(255), nullable=True)  # For subsidiary ledger tracking
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    transaction = relationship('Transaction', back_populates='postings')
    debit_account = relationship('Account', foreign_keys=[debit_account_id], back_populates='debit_postings')
    credit_account = relationship('Account', foreign_keys=[credit_account_id], back_populates='credit_postings')
    
    def __repr__(self):
        return f"<Posting(id={self.id}, amount={self.amount})>"


class Customer(Base):
    """Customer Master"""
    __tablename__ = 'customers'
    
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey('companies.id'), nullable=True)  # NULL = legacy, treat as 1
    code = Column(String(50), nullable=True)
    name = Column(String(255), nullable=False)
    tin = Column(String(50), nullable=True)  # Tax Identification Number
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    address = Column(Text, nullable=True)
    zip_code = Column(String(20), nullable=True)
    credit_limit = Column(DECIMAL(15,2), default=0.00)
    balance = Column(DECIMAL(15,2), default=0.00)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    company = relationship('Company', backref='customers')
    
    __table_args__ = (UniqueConstraint('company_id', 'code', name='uq_customer_company_code'),)
    
    def __repr__(self):
        return f"<Customer(id={self.id}, code='{self.code}', name='{self.name}')>"


class User(Base):
    """User Accounts for Authentication"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    username = Column(String(100), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)  # MANAGER, ACCOUNTING
    email = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', role='{self.role}')>"


# Database configuration
def get_mysql_engine():
    """Create MySQL database engine"""
    # Using your MySQL password: password
    DATABASE_URL = "mysql+pymysql://root:password@localhost/delodur_accounting"
    
    engine = create_engine(
        DATABASE_URL,
        echo=False,  # Set to True for SQL debugging
        pool_pre_ping=True,
        pool_recycle=300
    )
    return engine


def get_session(engine):
    """Get database session"""
    Session = sessionmaker(bind=engine)
    return Session()


def init_db():
    """Initialize database and create tables"""
    engine = get_mysql_engine()
    
    # Create all tables
    Base.metadata.create_all(engine)
    
    # Migrate database schema - add document_type column if it doesn't exist
    try:
        from sqlalchemy import inspect, text
        inspector = inspect(engine)
        
        # Check if document_type column exists in transactions table
        if 'transactions' in inspector.get_table_names():
            columns = [col['name'] for col in inspector.get_columns('transactions')]
            if 'document_type' not in columns:
                print("🔄 Adding document_type column to transactions table...")
                with engine.connect() as conn:
                    conn.execute(text("ALTER TABLE transactions ADD COLUMN document_type VARCHAR(10) NULL"))
                    conn.commit()
                print("✅ document_type column added successfully")
                
                # Migrate existing CV references to document_type
                print("🔄 Migrating existing CV references to document_type...")
                with engine.connect() as conn:
                    # Set document_type to 'CV' for transactions with CV- prefix in reference
                    conn.execute(text("""
                        UPDATE transactions 
                        SET document_type = 'CV' 
                        WHERE reference LIKE 'CV-%' OR reference LIKE 'CV -%' OR reference LIKE 'CV-%'
                    """))
                    conn.commit()
                print("✅ Existing CV references migrated")
    except Exception as e:
        print(f"⚠️  Migration warning: {e}")
    
    # Migrate old subsidiaries data to customers if needed
    try:
        from sqlalchemy import inspect, text
        inspector = inspect(engine)
        if 'subsidiaries' in inspector.get_table_names():
            print("⚠️  Subsidiaries table found. You may want to migrate data to customers before dropping the table.")
            print("   Run the migration script separately to map subsidiaries to customers.")
    except Exception as e:
        print(f"⚠️  Migration check warning: {e}")
    
    # Multi-company: add company_id columns and seed companies
    try:
        from sqlalchemy import inspect, text
        inspector = inspect(engine)
        for table, col in [('accounts', 'company_id'), ('transactions', 'company_id'), ('customers', 'company_id')]:
            if table in inspector.get_table_names():
                columns = [c['name'] for c in inspector.get_columns(table)]
                if col not in columns:
                    with engine.connect() as conn:
                        conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} INT NULL"))
                        conn.commit()
                    print(f"✅ Added {col} to {table}")
        # Add zip_code to customers if missing
        if 'customers' in inspector.get_table_names():
            cust_cols = [c['name'] for c in inspector.get_columns('customers')]
            if 'zip_code' not in cust_cols:
                with engine.connect() as conn:
                    conn.execute(text("ALTER TABLE customers ADD COLUMN zip_code VARCHAR(20) NULL"))
                    conn.commit()
                print("✅ Added zip_code to customers")
        # Ensure companies table exists and has rows
        if 'companies' in inspector.get_table_names():
            # Add company profile columns FIRST (before any ORM query on Company)
            inspector = inspect(engine)
            company_cols = [c['name'] for c in inspector.get_columns('companies')]
            company_profile_cols = [
                ('address', 'VARCHAR(500) NULL'),
                ('tin', 'VARCHAR(50) NULL'),
                ('zip_code', 'VARCHAR(20) NULL'),
                ('authorized_representative', 'VARCHAR(255) NULL'),
                ('authorized_representative_position', 'VARCHAR(255) NULL'),
                ('authorized_representative_tin', 'VARCHAR(50) NULL'),
            ]
            for col_name, col_ddl in company_profile_cols:
                if col_name not in company_cols:
                    with engine.connect() as conn:
                        conn.execute(text(f"ALTER TABLE companies ADD COLUMN {col_name} {col_ddl}"))
                        conn.commit()
                    print(f"✅ Added {col_name} to companies")

            session = get_session(engine)
            try:
                if session.query(Company).count() == 0:
                    for name in ['Delodur Corporation', 'German Motors Inc.', 'Amv Consultancy Corp']:
                        session.add(Company(name=name))
                    session.commit()
                    print("✅ Seeded 3 companies")
            finally:
                session.close()

            # Default authorized representative for all companies
            try:
                with engine.connect() as conn:
                    conn.execute(text("""
                        UPDATE companies
                        SET
                          authorized_representative = COALESCE(NULLIF(authorized_representative, ''), 'RONALD C. VERCASA'),
                          authorized_representative_position = COALESCE(NULLIF(authorized_representative_position, ''), 'ACCOUTING OFFICER'),
                          authorized_representative_tin = COALESCE(NULLIF(authorized_representative_tin, ''), '127 162 148 000')
                    """))
                    conn.commit()
            except Exception as auth_e:
                print(f"⚠️  Authorized representative default warning: {auth_e}")

            # Set existing rows to company_id = 1
            for table in ['accounts', 'transactions', 'customers']:
                if table in inspector.get_table_names():
                    columns = [c['name'] for c in inspector.get_columns(table)]
                    if 'company_id' in columns:
                        with engine.connect() as conn:
                            conn.execute(text(f"UPDATE {table} SET company_id = 1 WHERE company_id IS NULL"))
                            conn.commit()
            # accounts: drop old UNIQUE on account_code only, add composite UNIQUE (company_id, account_code)
            if 'accounts' in inspector.get_table_names():
                indexes = inspector.get_indexes('accounts')
                for idx in indexes:
                    if idx.get('unique') and 'account_code' in (idx.get('column_names') or []):
                        if idx.get('column_names') == ['account_code']:
                            name = idx.get('name') or 'account_code'
                            try:
                                with engine.connect() as conn:
                                    conn.execute(text(f"ALTER TABLE accounts DROP INDEX `{name}`"))
                                    conn.commit()
                                print(f"✅ Dropped old unique index on accounts.account_code ({name})")
                            except Exception as drop_e:
                                print(f"⚠️  Could not drop index {name}: {drop_e}")
                            break
                # Add composite unique if not present (refresh inspector after possible drop)
                inspector = inspect(engine)
                indexes_after = inspector.get_indexes('accounts')
                has_composite = any(
                    (idx.get('column_names') or []) == ['company_id', 'account_code']
                    for idx in indexes_after
                )
                if not has_composite:
                    try:
                        with engine.connect() as conn:
                            conn.execute(text(
                                "ALTER TABLE accounts ADD UNIQUE KEY uq_account_company_code (company_id, account_code)"
                            ))
                            conn.commit()
                        print("✅ Added composite unique uq_account_company_code (company_id, account_code)")
                    except Exception as add_e:
                        print(f"⚠️  Could not add composite unique: {add_e}")
            # customers: drop old UNIQUE on code only, add composite UNIQUE (company_id, code) so same code allowed per company
            if 'customers' in inspector.get_table_names():
                indexes = inspector.get_indexes('customers')
                for idx in indexes:
                    if idx.get('unique') and (idx.get('column_names') or []) == ['code']:
                        name = idx.get('name') or 'unique_code'
                        try:
                            with engine.connect() as conn:
                                conn.execute(text(f"ALTER TABLE customers DROP INDEX `{name}`"))
                                conn.commit()
                            print(f"✅ Dropped old unique index on customers.code ({name})")
                        except Exception as drop_e:
                            print(f"⚠️  Could not drop index {name}: {drop_e}")
                        break
                inspector = inspect(engine)
                indexes_after = inspector.get_indexes('customers')
                has_composite = any(
                    (idx.get('column_names') or []) == ['company_id', 'code']
                    for idx in indexes_after
                )
                if not has_composite:
                    try:
                        with engine.connect() as conn:
                            conn.execute(text(
                                "ALTER TABLE customers ADD UNIQUE KEY uq_customer_company_code (company_id, code)"
                            ))
                            conn.commit()
                        print("✅ Added composite unique uq_customer_company_code (company_id, code)")
                    except Exception as add_e:
                        print(f"⚠️  Could not add composite unique on customers: {add_e}")
            # Performance indexes (create if missing)
            for table, index_name, columns in [
                ('transactions', 'ix_transactions_company_date', ['company_id', 'date']),
                ('accounts', 'ix_accounts_company_type', ['company_id', 'type']),
            ]:
                if table in inspector.get_table_names():
                    idxs = inspector.get_indexes(table)
                    if not any((idx.get('column_names') or []) == columns for idx in idxs):
                        try:
                            with engine.connect() as conn:
                                conn.execute(text(
                                    f"ALTER TABLE {table} ADD INDEX `{index_name}` ({', '.join(columns)})"
                                ))
                                conn.commit()
                            print(f"✅ Added index {index_name} on {table}")
                        except Exception as idx_e:
                            print(f"⚠️  Index {index_name}: {idx_e}")
            inspector = inspect(engine)
    except Exception as e:
        print(f"⚠️  Company migration warning: {e}")
    
    session = get_session(engine)
    try:
        # Default chart of accounts template (same for all companies)
        def default_accounts_list(company_id):
            return [
                Account(company_id=company_id, account_code='10001', name='Petty Cash Fund', type='Asset'),
                Account(company_id=company_id, account_code='10002', name='Cash in Bank - BPI', type='Asset'),
                Account(company_id=company_id, account_code='10003', name='Cash in Bank - BDO', type='Asset'),
                Account(company_id=company_id, account_code='10101', name='Accounts Receivable - Trade', type='Asset'),
                Account(company_id=company_id, account_code='10102', name='Advances to Employees', type='Asset'),
                Account(company_id=company_id, account_code='10103', name='Advances to Officers', type='Asset'),
                Account(company_id=company_id, account_code='10201', name='Inventory - Raw Materials', type='Asset'),
                Account(company_id=company_id, account_code='10202', name='Inventory - Finished Goods', type='Asset'),
                Account(company_id=company_id, account_code='10301', name='Office Equipment', type='Asset'),
                Account(company_id=company_id, account_code='10302', name='Accumulated Depreciation - Office Equipment', type='Asset'),
                Account(company_id=company_id, account_code='20001', name='Accounts Payable - Trade', type='Liability'),
                Account(company_id=company_id, account_code='20002', name='Accrued Expenses', type='Liability'),
                Account(company_id=company_id, account_code='20003', name='Notes Payable', type='Liability'),
                Account(company_id=company_id, account_code='20101', name='SSS Payable', type='Liability'),
                Account(company_id=company_id, account_code='20102', name='PhilHealth Payable', type='Liability'),
                Account(company_id=company_id, account_code='20103', name='Pag-IBIG Payable', type='Liability'),
                Account(company_id=company_id, account_code='20104', name='Withholding Tax Payable', type='Liability'),
                Account(company_id=company_id, account_code='30001', name='Capital Stock', type='Equity'),
                Account(company_id=company_id, account_code='30002', name='Retained Earnings', type='Equity'),
                Account(company_id=company_id, account_code='30003', name='Current Year Earnings', type='Equity'),
                Account(company_id=company_id, account_code='40001', name='Sales Revenue', type='Income'),
                Account(company_id=company_id, account_code='40002', name='Service Revenue', type='Income'),
                Account(company_id=company_id, account_code='40003', name='Interest Income', type='Income'),
                Account(company_id=company_id, account_code='40004', name='Other Income', type='Income'),
                Account(company_id=company_id, account_code='50001', name='Office Supplies Expense', type='Expense'),
                Account(company_id=company_id, account_code='50002', name='Utilities Expense', type='Expense'),
                Account(company_id=company_id, account_code='50003', name='Rent Expense', type='Expense'),
                Account(company_id=company_id, account_code='50004', name='Salaries and Wages', type='Expense'),
                Account(company_id=company_id, account_code='50005', name='Professional Fees', type='Expense'),
                Account(company_id=company_id, account_code='50006', name='Transportation Expense', type='Expense'),
                Account(company_id=company_id, account_code='50007', name='Communication Expense', type='Expense'),
                Account(company_id=company_id, account_code='50008', name='Depreciation Expense', type='Expense'),
                Account(company_id=company_id, account_code='50009', name='Interest Expense', type='Expense'),
                Account(company_id=company_id, account_code='50010', name='Miscellaneous Expense', type='Expense'),
            ]
        # Seed default accounts per company that has none
        companies = session.query(Company).all()
        for co in companies:
            if session.query(Account).filter(Account.company_id == co.id).count() == 0:
                for acc in default_accounts_list(co.id):
                    session.add(acc)
                session.commit()
                print(f"Created default accounts for company: {co.name}")
        
        return engine
        
    except Exception as e:
        session.rollback()
        print(f"Error initializing database: {e}")
        raise
    finally:
        session.close()


def create_transaction(session, date, description, postings, reference=None, payable_name=None, check_number=None):
    """Create a new transaction with postings"""
    try:
        # Calculate total amount for figures and amount in words
        total_amount = sum(posting['amount'] for posting in postings if posting['type'] == 'debit')
        
        # Create transaction
        transaction = Transaction(
            date=date,
            description=description,
            reference=reference,
            transaction_type='Journal',
            payable_name=payable_name,
            check_number=check_number,
            figures=total_amount,
            amount_in_words=number_to_words(total_amount) + ' pesos' if total_amount else ''
        )
        session.add(transaction)
        session.flush()  # Get the transaction ID
        
        # Create postings
        for posting_data in postings:
            posting = Posting(
                transaction_id=transaction.id,
                debit_account_id=posting_data['account_id'] if posting_data['type'] == 'debit' else None,
                credit_account_id=posting_data['account_id'] if posting_data['type'] == 'credit' else None,
                amount=posting_data['amount'],
                subsidiary=posting_data.get('subsidiary', '')
            )
            session.add(posting)
        
        session.commit()
        return transaction
        
    except Exception as e:
        session.rollback()
        raise e


def number_to_words(amount):
    """Convert number to words (basic implementation)"""
    if amount == 0:
        return "zero"
    
    # This is a simplified version - you can enhance this
    ones = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
    teens = ["ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
    tens = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
    
    def convert_hundreds(n):
        result = ""
        if n >= 100:
            result += ones[n // 100] + " hundred "
            n %= 100
        if n >= 20:
            result += tens[n // 10] + " "
            n %= 10
        elif n >= 10:
            result += teens[n - 10] + " "
            n = 0
        if n > 0:
            result += ones[n] + " "
        return result.strip()
    
    if amount < 1000:
        return convert_hundreds(int(amount))
    elif amount < 1000000:
        thousands = int(amount // 1000)
        remainder = int(amount % 1000)
        result = convert_hundreds(thousands) + " thousand"
        if remainder > 0:
            result += " " + convert_hundreds(remainder)
        return result
    else:
        return str(int(amount))  # Fallback for very large numbers


if __name__ == "__main__":
    # Test the database connection
    try:
        engine = init_db()
        print("Database initialized successfully!")
        print("Connection URL: mysql+pymysql://root:@localhost/delodur_accounting")
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure MySQL is running and the database 'delodur_accounting' exists.")
