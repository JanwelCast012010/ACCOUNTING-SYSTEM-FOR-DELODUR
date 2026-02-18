"""
Full Accounting System - Database Models
"""
from datetime import datetime, date, timedelta
from sqlalchemy import create_engine, Column, Integer, String, Float, Date, ForeignKey, DateTime, Boolean, Text, Table
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

Base = declarative_base()


class Account(Base):
    """Chart of Accounts"""
    __tablename__ = 'accounts'
    
    id = Column(Integer, primary_key=True)
    account_code = Column(String(20), nullable=True)
    name = Column(String(100), nullable=False)
    type = Column(String(20), nullable=False)  # Asset, Liability, Equity, Income, Expense
    parent_id = Column(Integer, ForeignKey('accounts.id'), nullable=True)
    balance = Column(Float, default=0.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    debit_postings = relationship('Posting', foreign_keys='Posting.debit_account_id', back_populates='debit_account')
    credit_postings = relationship('Posting', foreign_keys='Posting.credit_account_id', back_populates='credit_account')
    parent = relationship('Account', remote_side=[id], backref='children')
    
    def __repr__(self):
        return f"<Account(code='{self.account_code}', name='{self.name}', type='{self.type}')>"


class Transaction(Base):
    """General Ledger Transactions"""
    __tablename__ = 'transactions'
    
    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False, default=datetime.utcnow)
    description = Column(String(200), nullable=False)
    reference = Column(String(100), nullable=True)
    transaction_type = Column(String(20), default='Journal')  # Journal, AR, AP, Auto
    period_id = Column(Integer, ForeignKey('periods.id'), nullable=True)
    created_by = Column(String(50), default='System')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    postings = relationship('Posting', back_populates='transaction', cascade='all, delete-orphan')
    period = relationship('Period', back_populates='transactions')
    
    def __repr__(self):
        return f"<Transaction(date='{self.date}', description='{self.description}')>"


class Posting(Base):
    """Transaction Postings (Debits and Credits)"""
    __tablename__ = 'postings'
    
    id = Column(Integer, primary_key=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False)
    debit_account_id = Column(Integer, ForeignKey('accounts.id'), nullable=True)
    credit_account_id = Column(Integer, ForeignKey('accounts.id'), nullable=True)
    amount = Column(Float, nullable=False)
    subsidiary = Column(String(100), nullable=True)  # Subsidiary information
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    transaction = relationship('Transaction', back_populates='postings')
    debit_account = relationship('Account', foreign_keys=[debit_account_id], back_populates='debit_postings')
    credit_account = relationship('Account', foreign_keys=[credit_account_id], back_populates='credit_postings')
    
    def __repr__(self):
        return f"<Posting(amount={self.amount}, debit={self.debit_account_id}, credit={self.credit_account_id})>"


class Customer(Base):
    """Customers for Accounts Receivable"""
    __tablename__ = 'customers'
    
    id = Column(Integer, primary_key=True)
    code = Column(String(50), nullable=True)
    name = Column(String(100), nullable=False)
    tin = Column(String(50), nullable=True)  # Tax Identification Number
    email = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=True)
    address = Column(Text, nullable=True)
    credit_limit = Column(Float, default=0.0)
    balance = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    invoices = relationship('Invoice', back_populates='customer')
    
    def __repr__(self):
        return f"<Customer(name='{self.name}', balance={self.balance})>"


class Supplier(Base):
    """Suppliers for Accounts Payable"""
    __tablename__ = 'suppliers'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=True)
    address = Column(Text, nullable=True)
    payment_terms = Column(Integer, default=30)  # Days
    balance = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    bills = relationship('Bill', back_populates='supplier')
    
    def __repr__(self):
        return f"<Supplier(name='{self.name}', balance={self.balance})>"


class Invoice(Base):
    """Invoices - Accounts Receivable"""
    __tablename__ = 'invoices'
    
    id = Column(Integer, primary_key=True)
    invoice_number = Column(String(50), unique=True, nullable=False)
    customer_id = Column(Integer, ForeignKey('customers.id'), nullable=False)
    date = Column(Date, nullable=False, default=datetime.utcnow)
    due_date = Column(Date, nullable=False)
    amount = Column(Float, nullable=False)
    tax = Column(Float, default=0.0)
    total = Column(Float, nullable=False)
    status = Column(String(20), default='Draft')  # Draft, Sent, Paid, Overdue, Cancelled
    description = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    customer = relationship('Customer', back_populates='invoices')
    payments = relationship('InvoicePayment', back_populates='invoice', cascade='all, delete-orphan')
    transaction = relationship('Transaction')
    
    def __repr__(self):
        return f"<Invoice(number='{self.invoice_number}', amount={self.total}, status='{self.status}')>"


class InvoicePayment(Base):
    """Payments received for Invoices"""
    __tablename__ = 'invoice_payments'
    
    id = Column(Integer, primary_key=True)
    invoice_id = Column(Integer, ForeignKey('invoices.id'), nullable=False)
    payment_date = Column(Date, nullable=False, default=datetime.utcnow)
    amount = Column(Float, nullable=False)
    payment_method = Column(String(50), default='Cash')
    reference = Column(String(100), nullable=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    invoice = relationship('Invoice', back_populates='payments')
    transaction = relationship('Transaction')
    
    def __repr__(self):
        return f"<InvoicePayment(invoice_id={self.invoice_id}, amount={self.amount})>"


class Bill(Base):
    """Bills - Accounts Payable"""
    __tablename__ = 'bills'
    
    id = Column(Integer, primary_key=True)
    bill_number = Column(String(50), unique=True, nullable=False)
    supplier_id = Column(Integer, ForeignKey('suppliers.id'), nullable=False)
    date = Column(Date, nullable=False, default=datetime.utcnow)
    due_date = Column(Date, nullable=False)
    amount = Column(Float, nullable=False)
    tax = Column(Float, default=0.0)
    total = Column(Float, nullable=False)
    status = Column(String(20), default='Draft')  # Draft, Received, Paid, Overdue, Cancelled
    description = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    supplier = relationship('Supplier', back_populates='bills')
    payments = relationship('BillPayment', back_populates='bill', cascade='all, delete-orphan')
    transaction = relationship('Transaction')
    
    def __repr__(self):
        return f"<Bill(number='{self.bill_number}', amount={self.total}, status='{self.status}')>"


class BillPayment(Base):
    """Payments made for Bills"""
    __tablename__ = 'bill_payments'
    
    id = Column(Integer, primary_key=True)
    bill_id = Column(Integer, ForeignKey('bills.id'), nullable=False)
    payment_date = Column(Date, nullable=False, default=datetime.utcnow)
    amount = Column(Float, nullable=False)
    payment_method = Column(String(50), default='Cash')
    reference = Column(String(100), nullable=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    bill = relationship('Bill', back_populates='payments')
    transaction = relationship('Transaction')
    
    def __repr__(self):
        return f"<BillPayment(bill_id={self.bill_id}, amount={self.amount})>"


class Period(Base):
    """Accounting Periods (Month/Quarter/Year)"""
    __tablename__ = 'periods'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    is_closed = Column(Boolean, default=False)
    closed_at = Column(DateTime, nullable=True)
    closed_by = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    transactions = relationship('Transaction', back_populates='period')
    
    def __repr__(self):
        return f"<Period(name='{self.name}', closed={self.is_closed})>"


class AuditLog(Base):
    """Audit Trail"""
    __tablename__ = 'audit_log'
    
    id = Column(Integer, primary_key=True)
    user = Column(String(50), nullable=False)
    action = Column(String(50), nullable=False)  # Create, Update, Delete
    table_name = Column(String(50), nullable=False)
    record_id = Column(Integer, nullable=False)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    ip_address = Column(String(50), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<AuditLog(user='{self.user}', action='{self.action}', table='{self.table_name}')>"


class Subsidiary(Base):
    """Subsidiary Ledger"""
    __tablename__ = 'subsidiaries'
    
    id = Column(Integer, primary_key=True)
    account_id = Column(Integer, ForeignKey('accounts.id'), nullable=True)  # Original account (nullable for flexibility)
    subcode = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    account = relationship('Account', foreign_keys=[account_id], backref='primary_subsidiaries')
    linked_accounts = relationship('Account', secondary='account_subsidiary_links', backref='linked_subsidiaries')
    linked_customers = relationship('Customer', secondary='subsidiary_customer_links', backref='linked_subsidiaries')
    linked_suppliers = relationship('Supplier', secondary='subsidiary_supplier_links', backref='linked_subsidiaries')
    
    def __repr__(self):
        return f"<Subsidiary(id={self.id}, subcode='{self.subcode}', name='{self.name}')>"


# Many-to-many relationship tables
account_subsidiary_links = Table(
    'account_subsidiary_links',
    Base.metadata,
    Column('account_id', Integer, ForeignKey('accounts.id'), primary_key=True),
    Column('subsidiary_id', Integer, ForeignKey('subsidiaries.id'), primary_key=True),
    Column('created_at', DateTime, default=datetime.utcnow)
)

subsidiary_customer_links = Table(
    'subsidiary_customer_links',
    Base.metadata,
    Column('subsidiary_id', Integer, ForeignKey('subsidiaries.id'), primary_key=True),
    Column('customer_id', Integer, ForeignKey('customers.id'), primary_key=True),
    Column('created_at', DateTime, default=datetime.utcnow)
)

subsidiary_supplier_links = Table(
    'subsidiary_supplier_links',
    Base.metadata,
    Column('subsidiary_id', Integer, ForeignKey('subsidiaries.id'), primary_key=True),
    Column('supplier_id', Integer, ForeignKey('suppliers.id'), primary_key=True),
    Column('created_at', DateTime, default=datetime.utcnow)
)


# Database setup
def init_db():
    """Initialize the database and create default accounts"""
    import os
    from sqlalchemy import inspect
    
    engine = create_engine('sqlite:///accounting.db', echo=False)
    
    # Check if database exists and has old schema
    db_file = 'accounting.db'
    needs_recreate = False
    
    if os.path.exists(db_file):
        try:
            inspector = inspect(engine)
            if 'accounts' in inspector.get_table_names():
                accounts_columns = [col['name'] for col in inspector.get_columns('accounts')]
                if 'account_code' not in accounts_columns:
                    # Old schema detected - need to recreate
                    needs_recreate = True
            
            if 'postings' in inspector.get_table_names():
                postings_columns = [col['name'] for col in inspector.get_columns('postings')]
                if 'subsidiary' not in postings_columns:
                    # Old schema detected - need to recreate
                    needs_recreate = True
        except Exception:
            # If inspection fails, assume old schema
            needs_recreate = True
    
    if needs_recreate:
        print("⚠️  Old database schema detected. Recreating database with new schema...")
        print("   (This will reset all data)")
        engine.dispose()
        if os.path.exists(db_file):
            os.remove(db_file)
        engine = create_engine('sqlite:///accounting.db', echo=False)
    
    # Create all tables
    Base.metadata.create_all(engine)
    
    # Create default chart of accounts
    session = get_session(engine)
    try:
        # Check if accounts already exist
        if session.query(Account).count() == 0:
            default_accounts = [
                # Assets
                {'code': '1000', 'name': 'Cash', 'type': 'Asset'},
                {'code': '1100', 'name': 'Accounts Receivable', 'type': 'Asset'},
                {'code': '1200', 'name': 'Inventory', 'type': 'Asset'},
                {'code': '1300', 'name': 'Prepaid Expenses', 'type': 'Asset'},
                {'code': '1400', 'name': 'Fixed Assets', 'type': 'Asset'},
                # Liabilities
                {'code': '2000', 'name': 'Accounts Payable', 'type': 'Liability'},
                {'code': '2100', 'name': 'Accrued Expenses', 'type': 'Liability'},
                {'code': '2200', 'name': 'Short-term Debt', 'type': 'Liability'},
                {'code': '2300', 'name': 'Long-term Debt', 'type': 'Liability'},
                # Equity
                {'code': '3000', 'name': "Owner's Equity", 'type': 'Equity'},
                {'code': '3100', 'name': 'Retained Earnings', 'type': 'Equity'},
                # Income
                {'code': '4000', 'name': 'Sales Revenue', 'type': 'Income'},
                {'code': '4100', 'name': 'Other Income', 'type': 'Income'},
                # Expenses
                {'code': '5000', 'name': 'Cost of Goods Sold', 'type': 'Expense'},
                {'code': '5100', 'name': 'Operating Expenses', 'type': 'Expense'},
                {'code': '5200', 'name': 'Administrative Expenses', 'type': 'Expense'},
            ]
            
            for acc_data in default_accounts:
                account = Account(
                    account_code=acc_data['code'],
                    name=acc_data['name'],
                    type=acc_data['type'],
                    balance=0.0
                )
                session.add(account)
            
            session.commit()
    finally:
        session.close()
    
    return engine


def get_session(engine):
    """Get a database session"""
    Session = sessionmaker(bind=engine)
    return Session()
