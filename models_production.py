"""
Production-Ready Database Models with Security
Enhanced DELODUR CORPORATION Accounting System
"""
from datetime import datetime, date, timedelta
from sqlalchemy import create_engine, Column, Integer, String, Float, Date, ForeignKey, DateTime, Boolean, Text, DECIMAL
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from werkzeug.security import generate_password_hash, check_password_hash
import pymysql
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

Base = declarative_base()


class User(Base):
    """User Management with Authentication"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    username = Column(String(50), nullable=False, unique=True)
    email = Column(String(100), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False, default='user')  # admin, accountant, user, viewer
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def set_password(self, password):
        """Set password hash"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check password"""
        return check_password_hash(self.password_hash, password)
    
    def has_permission(self, action):
        """Check user permissions"""
        permissions = {
            'admin': ['create', 'read', 'update', 'delete', 'manage_users', 'backup', 'reports'],
            'accountant': ['create', 'read', 'update', 'reports'],
            'user': ['create', 'read', 'update'],
            'viewer': ['read', 'reports']
        }
        return action in permissions.get(self.role, [])
    
    def __repr__(self):
        return f"<User(username='{self.username}', role='{self.role}')>"


class AuditLog(Base):
    """Audit Trail for all system activities"""
    __tablename__ = 'audit_logs'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    action = Column(String(50), nullable=False)  # create, update, delete, login, logout
    table_name = Column(String(50), nullable=True)
    record_id = Column(Integer, nullable=True)
    old_values = Column(Text, nullable=True)  # JSON of old values
    new_values = Column(Text, nullable=True)  # JSON of new values
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship('User', backref='audit_logs')
    
    def __repr__(self):
        return f"<AuditLog(action='{self.action}', user_id={self.user_id})>"


class Account(Base):
    """Chart of Accounts"""
    __tablename__ = 'accounts'
    
    id = Column(Integer, primary_key=True)
    account_code = Column(String(20), nullable=False, unique=True)
    name = Column(String(255), nullable=False)
    type = Column(String(20), nullable=False)  # Asset, Liability, Equity, Income, Expense
    parent_id = Column(Integer, ForeignKey('accounts.id'), nullable=True)
    balance = Column(DECIMAL(15,2), default=0.00)
    is_active = Column(Boolean, default=True)
    created_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    debit_postings = relationship('Posting', foreign_keys='Posting.debit_account_id', back_populates='debit_account')
    credit_postings = relationship('Posting', foreign_keys='Posting.credit_account_id', back_populates='credit_account')
    parent = relationship('Account', remote_side=[id], backref='children')
    created_by_user = relationship('User', backref='created_accounts')
    
    def __repr__(self):
        return f"<Account(code='{self.account_code}', name='{self.name}', type='{self.type}')>"


class Transaction(Base):
    """General Ledger Transactions"""
    __tablename__ = 'transactions'
    
    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False, default=datetime.utcnow)
    description = Column(Text, nullable=False)
    reference = Column(String(100), nullable=True)
    transaction_type = Column(String(20), default='Journal')  # Journal, Sale, Purchase, Payment, Receipt
    
    # Voucher specific fields
    payable_name = Column(String(255), nullable=True)
    check_number = Column(String(50), nullable=True)
    amount_in_words = Column(Text, nullable=True)
    figures = Column(DECIMAL(15,2), nullable=True)
    
    # Audit fields
    created_by = Column(Integer, ForeignKey('users.id'), nullable=False)
    approved_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    is_approved = Column(Boolean, default=False)
    approval_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    postings = relationship('Posting', back_populates='transaction', cascade='all, delete-orphan')
    created_by_user = relationship('User', foreign_keys=[created_by], backref='created_transactions')
    approved_by_user = relationship('User', foreign_keys=[approved_by], backref='approved_transactions')
    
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
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    address = Column(Text, nullable=True)
    credit_limit = Column(DECIMAL(15,2), default=0.00)
    balance = Column(DECIMAL(15,2), default=0.00)
    is_active = Column(Boolean, default=True)
    created_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    created_by_user = relationship('User', backref='created_customers')
    
    def __repr__(self):
        return f"<Customer(id={self.id}, name='{self.name}')>"


class Subsidiary(Base):
    """Subsidiary Ledger"""
    __tablename__ = 'subsidiaries'
    
    id = Column(Integer, primary_key=True)
    account_id = Column(Integer, ForeignKey('accounts.id'), nullable=False)
    subcode = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    account = relationship('Account', backref='subsidiaries')
    created_by_user = relationship('User', backref='created_subsidiaries')
    
    def __repr__(self):
        return f"<Subsidiary(id={self.id}, subcode='{self.subcode}', name='{self.name}')>"


class SystemSettings(Base):
    """System Configuration"""
    __tablename__ = 'system_settings'
    
    id = Column(Integer, primary_key=True)
    key = Column(String(100), nullable=False, unique=True)
    value = Column(Text, nullable=True)
    description = Column(String(255), nullable=True)
    updated_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    updated_by_user = relationship('User', backref='updated_settings')


# Database configuration
def get_mysql_engine():
    """Create MySQL database engine with environment variables"""
    # Get database configuration from environment variables
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = os.getenv('DB_PORT', '3306')
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', 'password')
    DB_NAME = os.getenv('DB_NAME', 'delodur_accounting')
    
    DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    
    engine = create_engine(
        DATABASE_URL,
        echo=False,  # Set to True for SQL debugging
        pool_pre_ping=True,
        pool_recycle=300,
        pool_size=10,
        max_overflow=20
    )
    return engine


def get_session(engine):
    """Get database session"""
    Session = sessionmaker(bind=engine)
    return Session()


def init_production_db():
    """Initialize production database with security"""
    engine = get_mysql_engine()
    
    # Create all tables
    Base.metadata.create_all(engine)
    
    session = get_session(engine)
    try:
        # Create default admin user if not exists
        admin_user = session.query(User).filter(User.username == 'admin').first()
        if not admin_user:
            admin_user = User(
                username='admin',
                email='admin@delodur.com',
                full_name='System Administrator',
                role='admin'
            )
            admin_user.set_password('DelodurAdmin2024!')  # Change this password!
            session.add(admin_user)
            session.commit()
            print("Default admin user created: admin / DelodurAdmin2024!")
        
        # Create default system settings
        settings = [
            ('company_name', 'DELODUR CORPORATION', 'Company name for reports'),
            ('fiscal_year_start', '01-01', 'Fiscal year start (MM-DD)'),
            ('currency_symbol', '₱', 'Currency symbol'),
            ('backup_enabled', 'true', 'Enable automatic backups'),
            ('audit_retention_days', '2555', 'Days to retain audit logs (7 years)'),
        ]
        
        for key, value, description in settings:
            setting = session.query(SystemSettings).filter(SystemSettings.key == key).first()
            if not setting:
                setting = SystemSettings(key=key, value=value, description=description)
                session.add(setting)
        
        session.commit()
        return engine
        
    except Exception as e:
        session.rollback()
        print(f"Error initializing production database: {e}")
        raise
    finally:
        session.close()


def log_audit_event(session, user_id, action, table_name=None, record_id=None, 
                   old_values=None, new_values=None, ip_address=None, user_agent=None):
    """Log audit event"""
    try:
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            table_name=table_name,
            record_id=record_id,
            old_values=old_values,
            new_values=new_values,
            ip_address=ip_address,
            user_agent=user_agent
        )
        session.add(audit_log)
        session.commit()
    except Exception as e:
        print(f"Error logging audit event: {e}")


if __name__ == "__main__":
    # Test the database connection
    try:
        engine = init_production_db()
        print("Production database initialized successfully!")
        print("Connection URL: mysql+pymysql://[user]:[password]@[host]/delodur_accounting")
    except Exception as e:
        print(f"Error: {e}")
        print("Make sure MySQL is running and environment variables are set.")
