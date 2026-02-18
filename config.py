"""
Configuration Management for DELODUR CORPORATION Accounting System
Production, Development, and Testing configurations
"""
import os
from datetime import timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Base configuration"""
    
    # Flask Configuration
    SECRET_KEY = os.getenv('SECRET_KEY', 'DelodurSecretKey2024!ChangeThis!')
    JSON_SORT_KEYS = False
    
    # Database Configuration
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = os.getenv('DB_PORT', '3306')
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', 'password')
    DB_NAME = os.getenv('DB_NAME', 'delodur_accounting')
    
    @property
    def DATABASE_URL(self):
        return f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    # Session Configuration
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = timedelta(hours=int(os.getenv('SESSION_TIMEOUT_HOURS', 8)))
    
    # File Upload Configuration
    UPLOAD_FOLDER = 'uploads'
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_FILE_SIZE_MB', 16)) * 1024 * 1024
    ALLOWED_EXTENSIONS = {'xlsx', 'xls', 'csv', 'pdf'}
    
    # Security Configuration
    MAX_LOGIN_ATTEMPTS = int(os.getenv('MAX_LOGIN_ATTEMPTS', 5))
    RATE_LIMIT_PER_MINUTE = int(os.getenv('RATE_LIMIT_PER_MINUTE', 100))
    
    # Company Information
    COMPANY_NAME = os.getenv('COMPANY_NAME', 'DELODUR CORPORATION')
    COMPANY_ADDRESS = os.getenv('COMPANY_ADDRESS', 'Your Company Address')
    COMPANY_PHONE = os.getenv('COMPANY_PHONE', 'Your Phone Number')
    COMPANY_EMAIL = os.getenv('COMPANY_EMAIL', 'admin@delodur.com')
    
    # Backup Configuration
    BACKUP_ENABLED = os.getenv('BACKUP_ENABLED', 'true').lower() == 'true'
    BACKUP_SCHEDULE = os.getenv('BACKUP_SCHEDULE', 'daily')
    BACKUP_RETENTION_DAYS = int(os.getenv('BACKUP_RETENTION_DAYS', 30))
    BACKUP_PATH = os.getenv('BACKUP_PATH', './backups')
    
    # Logging Configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'delodur_accounting.log')
    AUDIT_RETENTION_DAYS = int(os.getenv('AUDIT_RETENTION_DAYS', 2555))  # 7 years
    
    # Email Configuration (Optional)
    SMTP_SERVER = os.getenv('SMTP_SERVER')
    SMTP_PORT = int(os.getenv('SMTP_PORT', 587))
    SMTP_USERNAME = os.getenv('SMTP_USERNAME')
    SMTP_PASSWORD = os.getenv('SMTP_PASSWORD')
    SMTP_USE_TLS = os.getenv('SMTP_USE_TLS', 'true').lower() == 'true'


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    TESTING = False
    
    # Less strict security for development
    SESSION_COOKIE_SECURE = False
    
    # Development database (can be different)
    DB_NAME = os.getenv('DEV_DB_NAME', 'delodur_accounting_dev')
    
    # More verbose logging
    LOG_LEVEL = 'DEBUG'


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False
    
    # Strict security settings
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    
    # Production optimizations
    JSON_SORT_KEYS = False
    
    # Enhanced security
    MAX_LOGIN_ATTEMPTS = 3
    RATE_LIMIT_PER_MINUTE = 60


class TestingConfig(Config):
    """Testing configuration"""
    DEBUG = True
    TESTING = True
    
    # Test database
    DB_NAME = os.getenv('TEST_DB_NAME', 'delodur_accounting_test')
    
    # Disable CSRF for testing
    WTF_CSRF_ENABLED = False
    
    # Shorter session timeout for testing
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config(config_name=None):
    """Get configuration based on environment"""
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'development')
    
    return config.get(config_name, config['default'])
