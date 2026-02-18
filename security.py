"""
Security Middleware and Validation for DELODUR CORPORATION Accounting System
Production-grade security features
"""
import re
import html
import json
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, session, current_app
from werkzeug.security import safe_str_cmp
import logging

# Security logger
security_logger = logging.getLogger('security')
security_handler = logging.FileHandler('security.log')
security_handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s: %(message)s'))
security_logger.addHandler(security_handler)
security_logger.setLevel(logging.WARNING)


class SecurityValidator:
    """Input validation and sanitization"""
    
    @staticmethod
    def validate_account_code(code):
        """Validate account code format"""
        if not code or not isinstance(code, str):
            return False, "Account code is required"
        
        # Allow only alphanumeric characters and hyphens
        if not re.match(r'^[A-Za-z0-9-]{1,20}$', code):
            return False, "Account code must be alphanumeric (1-20 characters)"
        
        return True, None
    
    @staticmethod
    def validate_amount(amount):
        """Validate monetary amount"""
        try:
            amount = float(amount)
            if amount < 0:
                return False, "Amount cannot be negative"
            if amount > 999999999.99:
                return False, "Amount too large"
            return True, None
        except (ValueError, TypeError):
            return False, "Invalid amount format"
    
    @staticmethod
    def validate_date(date_str):
        """Validate date format"""
        try:
            datetime.strptime(date_str, '%Y-%m-%d')
            return True, None
        except ValueError:
            return False, "Invalid date format (YYYY-MM-DD required)"
    
    @staticmethod
    def sanitize_string(text, max_length=255):
        """Sanitize string input"""
        if not text:
            return ""
        
        # Remove HTML tags and escape special characters
        text = html.escape(str(text).strip())
        
        # Truncate if too long
        if len(text) > max_length:
            text = text[:max_length]
        
        return text
    
    @staticmethod
    def validate_email(email):
        """Validate email format"""
        if not email:
            return False, "Email is required"
        
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            return False, "Invalid email format"
        
        return True, None
    
    @staticmethod
    def validate_username(username):
        """Validate username format"""
        if not username or len(username) < 3:
            return False, "Username must be at least 3 characters"
        
        if len(username) > 50:
            return False, "Username too long (max 50 characters)"
        
        # Allow only alphanumeric and underscore
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            return False, "Username can only contain letters, numbers, and underscores"
        
        return True, None
    
    @staticmethod
    def validate_password(password):
        """Validate password strength"""
        if not password or len(password) < 8:
            return False, "Password must be at least 8 characters"
        
        if len(password) > 128:
            return False, "Password too long (max 128 characters)"
        
        # Check for at least one uppercase, lowercase, digit, and special character
        if not re.search(r'[A-Z]', password):
            return False, "Password must contain at least one uppercase letter"
        
        if not re.search(r'[a-z]', password):
            return False, "Password must contain at least one lowercase letter"
        
        if not re.search(r'\d', password):
            return False, "Password must contain at least one digit"
        
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            return False, "Password must contain at least one special character"
        
        return True, None


class SecurityMiddleware:
    """Security middleware for request processing"""
    
    def __init__(self, app=None):
        self.app = app
        self.failed_attempts = {}  # IP -> (count, last_attempt)
        self.blocked_ips = set()
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize security middleware"""
        app.before_request(self.before_request)
        app.after_request(self.after_request)
    
    def before_request(self):
        """Process request before handling"""
        client_ip = self.get_client_ip()
        
        # Check if IP is blocked
        if client_ip in self.blocked_ips:
            security_logger.warning(f"Blocked IP attempted access: {client_ip}")
            return jsonify({'error': 'Access denied'}), 403
        
        # Check rate limiting for login attempts
        if request.endpoint == 'login' and request.method == 'POST':
            if self.is_rate_limited(client_ip):
                security_logger.warning(f"Rate limited login attempt from: {client_ip}")
                return jsonify({'error': 'Too many login attempts. Try again later.'}), 429
        
        # Validate content type for POST/PUT requests
        if request.method in ['POST', 'PUT'] and request.content_type:
            if 'application/json' not in request.content_type:
                return jsonify({'error': 'Invalid content type'}), 400
        
        # Check request size
        if request.content_length and request.content_length > 16 * 1024 * 1024:  # 16MB
            return jsonify({'error': 'Request too large'}), 413
    
    def after_request(self, response):
        """Process response after handling"""
        # Add security headers
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'"
        
        return response
    
    def get_client_ip(self):
        """Get client IP address"""
        if request.headers.get('X-Forwarded-For'):
            return request.headers.get('X-Forwarded-For').split(',')[0].strip()
        elif request.headers.get('X-Real-IP'):
            return request.headers.get('X-Real-IP')
        else:
            return request.remote_addr
    
    def is_rate_limited(self, ip):
        """Check if IP is rate limited"""
        now = datetime.utcnow()
        
        if ip in self.failed_attempts:
            count, last_attempt = self.failed_attempts[ip]
            
            # Reset counter if more than 15 minutes passed
            if now - last_attempt > timedelta(minutes=15):
                del self.failed_attempts[ip]
                return False
            
            # Block if more than 5 attempts in 15 minutes
            if count >= 5:
                self.blocked_ips.add(ip)
                return True
        
        return False
    
    def record_failed_login(self, ip):
        """Record failed login attempt"""
        now = datetime.utcnow()
        
        if ip in self.failed_attempts:
            count, _ = self.failed_attempts[ip]
            self.failed_attempts[ip] = (count + 1, now)
        else:
            self.failed_attempts[ip] = (1, now)
    
    def clear_failed_attempts(self, ip):
        """Clear failed attempts for IP (on successful login)"""
        if ip in self.failed_attempts:
            del self.failed_attempts[ip]


def validate_json_input(required_fields=None, optional_fields=None):
    """Decorator to validate JSON input"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not request.is_json:
                return jsonify({'error': 'JSON data required'}), 400
            
            data = request.get_json()
            if not data:
                return jsonify({'error': 'Invalid JSON data'}), 400
            
            # Check required fields
            if required_fields:
                for field in required_fields:
                    if field not in data or data[field] is None:
                        return jsonify({'error': f'Field "{field}" is required'}), 400
            
            # Sanitize all string fields
            for key, value in data.items():
                if isinstance(value, str):
                    data[key] = SecurityValidator.sanitize_string(value)
            
            # Store sanitized data back to request
            request.json = data
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def validate_account_data(f):
    """Decorator to validate account creation/update data"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        data = request.get_json()
        
        # Validate account code
        if 'account_code' in data:
            valid, error = SecurityValidator.validate_account_code(data['account_code'])
            if not valid:
                return jsonify({'error': error}), 400
        
        # Validate balance
        if 'balance' in data:
            valid, error = SecurityValidator.validate_amount(data['balance'])
            if not valid:
                return jsonify({'error': error}), 400
        
        return f(*args, **kwargs)
    return decorated_function


def validate_transaction_data(f):
    """Decorator to validate transaction data"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        data = request.get_json()
        
        # Validate date
        if 'date' in data:
            valid, error = SecurityValidator.validate_date(data['date'])
            if not valid:
                return jsonify({'error': error}), 400
        
        # Validate postings
        if 'postings' in data:
            if not isinstance(data['postings'], list) or len(data['postings']) == 0:
                return jsonify({'error': 'At least one posting is required'}), 400
            
            total_debits = 0
            total_credits = 0
            
            for posting in data['postings']:
                # Validate amount
                if 'amount' not in posting:
                    return jsonify({'error': 'Posting amount is required'}), 400
                
                valid, error = SecurityValidator.validate_amount(posting['amount'])
                if not valid:
                    return jsonify({'error': f'Posting {error}'}), 400
                
                # Validate account ID
                if 'account_id' not in posting:
                    return jsonify({'error': 'Posting account_id is required'}), 400
                
                # Calculate totals
                if posting.get('type') == 'debit':
                    total_debits += float(posting['amount'])
                elif posting.get('type') == 'credit':
                    total_credits += float(posting['amount'])
            
            # Check if debits equal credits
            if abs(total_debits - total_credits) > 0.01:  # Allow for small rounding differences
                return jsonify({'error': 'Total debits must equal total credits'}), 400
        
        return f(*args, **kwargs)
    return decorated_function


def log_security_event(event_type, details, severity='WARNING'):
    """Log security events"""
    client_ip = request.remote_addr if request else 'Unknown'
    user_id = session.get('user_id', 'Anonymous') if session else 'Anonymous'
    
    log_message = f"Security Event: {event_type} | User: {user_id} | IP: {client_ip} | Details: {details}"
    
    if severity == 'CRITICAL':
        security_logger.critical(log_message)
    elif severity == 'ERROR':
        security_logger.error(log_message)
    else:
        security_logger.warning(log_message)


# SQL Injection Prevention
def prevent_sql_injection(query_params):
    """Basic SQL injection prevention"""
    dangerous_patterns = [
        r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|EXECUTE)\b)",
        r"(--|#|/\*|\*/)",
        r"(\b(UNION|OR|AND)\b.*\b(SELECT|INSERT|UPDATE|DELETE)\b)",
        r"(\b(SCRIPT|JAVASCRIPT|VBSCRIPT)\b)",
    ]
    
    for param in query_params:
        if isinstance(param, str):
            for pattern in dangerous_patterns:
                if re.search(pattern, param.upper()):
                    log_security_event('SQL_INJECTION_ATTEMPT', f'Suspicious query: {param}', 'CRITICAL')
                    return False
    
    return True


# XSS Prevention
def sanitize_output(data):
    """Sanitize output data to prevent XSS"""
    if isinstance(data, dict):
        return {key: sanitize_output(value) for key, value in data.items()}
    elif isinstance(data, list):
        return [sanitize_output(item) for item in data]
    elif isinstance(data, str):
        return html.escape(data)
    else:
        return data
