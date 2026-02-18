"""
Production-Ready DELODUR CORPORATION Accounting System
Enhanced with Security, Authentication, and Production Features
"""
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from datetime import datetime, date, timedelta
import pandas as pd
import openpyxl
from werkzeug.utils import secure_filename
import os
import json
import logging
from functools import wraps
from models_production import (
    init_production_db, get_session, get_mysql_engine, 
    User, Account, Transaction, Posting, Customer, Subsidiary, AuditLog, SystemSettings,
    log_audit_event
)
from sqlalchemy import func, or_, and_
from sqlalchemy.orm import joinedload

# Initialize Flask app with security
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'DelodurSecretKey2024!ChangeThis!')
app.config['JSON_SORT_KEYS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['SESSION_COOKIE_SECURE'] = True  # HTTPS only
app.config['SESSION_COOKIE_HTTPONLY'] = True  # No JavaScript access
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=8)  # 8 hour sessions

# Rate limiting
limiter = Limiter(
    app,
    key_func=get_remote_address,
    default_limits=["1000 per hour", "100 per minute"]
)

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s: %(message)s',
    handlers=[
        logging.FileHandler('delodur_accounting.log'),
        logging.StreamHandler()
    ]
)

# Create uploads directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize database
engine = init_production_db()


# ==================== AUTHENTICATION DECORATORS ====================

def login_required(f):
    """Require user to be logged in"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function


def permission_required(permission):
    """Require specific permission"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                return jsonify({'error': 'Authentication required'}), 401
            
            db_session = get_session(engine)
            try:
                user = db_session.query(User).filter(User.id == session['user_id']).first()
                if not user or not user.has_permission(permission):
                    return jsonify({'error': 'Insufficient permissions'}), 403
                return f(*args, **kwargs)
            finally:
                db_session.close()
        return decorated_function
    return decorator


def get_current_user():
    """Get current logged in user"""
    if 'user_id' not in session:
        return None
    
    db_session = get_session(engine)
    try:
        return db_session.query(User).filter(User.id == session['user_id']).first()
    finally:
        db_session.close()


# ==================== AUTHENTICATION ROUTES ====================

@app.route('/login')
def login_page():
    """Login page"""
    return render_template('login.html')


@app.route('/api/login', methods=['POST'])
@limiter.limit("5 per minute")  # Rate limit login attempts
def login():
    """User login"""
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    
    db_session = get_session(engine)
    try:
        user = db_session.query(User).filter(
            User.username == username,
            User.is_active == True
        ).first()
        
        if user and user.check_password(password):
            # Successful login
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            session.permanent = True
            
            # Update last login
            user.last_login = datetime.utcnow()
            db_session.commit()
            
            # Log audit event
            log_audit_event(
                db_session, user.id, 'login',
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            app.logger.info(f"User {username} logged in successfully")
            return jsonify({
                'message': 'Login successful',
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'full_name': user.full_name,
                    'role': user.role
                }
            })
        else:
            # Failed login
            app.logger.warning(f"Failed login attempt for username: {username}")
            return jsonify({'error': 'Invalid username or password'}), 401
            
    except Exception as e:
        app.logger.error(f"Login error: {e}")
        return jsonify({'error': 'Login failed'}), 500
    finally:
        db_session.close()


@app.route('/api/logout', methods=['POST'])
@login_required
def logout():
    """User logout"""
    user_id = session.get('user_id')
    username = session.get('username')
    
    # Log audit event
    db_session = get_session(engine)
    try:
        log_audit_event(
            db_session, user_id, 'logout',
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
    finally:
        db_session.close()
    
    session.clear()
    app.logger.info(f"User {username} logged out")
    return jsonify({'message': 'Logout successful'})


@app.route('/api/user/profile')
@login_required
def get_user_profile():
    """Get current user profile"""
    user = get_current_user()
    if user:
        return jsonify({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'full_name': user.full_name,
            'role': user.role,
            'last_login': user.last_login.isoformat() if user.last_login else None
        })
    return jsonify({'error': 'User not found'}), 404


# ==================== MAIN ROUTES ====================

@app.route('/')
def index():
    """Main dashboard - require authentication"""
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    return render_template('index.html')


# ==================== ACCOUNTS ====================

@app.route('/api/accounts', methods=['GET'])
@login_required
@permission_required('read')
def get_accounts():
    """Get all accounts"""
    db_session = get_session(engine)
    try:
        accounts = db_session.query(Account).order_by(Account.account_code).all()
        return jsonify([{
            'id': a.id,
            'account_code': a.account_code,
            'name': a.name,
            'type': a.type,
            'parent_id': a.parent_id,
            'balance': float(a.balance),
            'is_active': a.is_active
        } for a in accounts])
    finally:
        db_session.close()


@app.route('/api/accounts', methods=['POST'])
@login_required
@permission_required('create')
def create_account():
    """Create a new account"""
    data = request.json
    db_session = get_session(engine)
    try:
        account = Account(
            account_code=data['account_code'],
            name=data['name'],
            type=data['type'],
            parent_id=data.get('parent_id'),
            balance=data.get('balance', 0.0),
            created_by=session['user_id']
        )
        db_session.add(account)
        db_session.commit()
        
        # Log audit event
        log_audit_event(
            db_session, session['user_id'], 'create', 'accounts', account.id,
            new_values=json.dumps(data),
            ip_address=request.remote_addr
        )
        
        app.logger.info(f"Account {account.account_code} created by user {session['username']}")
        return jsonify({'message': 'Account created successfully', 'id': account.id})
    except Exception as e:
        db_session.rollback()
        app.logger.error(f"Error creating account: {e}")
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


# ==================== JOURNAL ENTRIES ====================

@app.route('/api/journal', methods=['GET'])
@login_required
@permission_required('read')
def get_journal_entries():
    """Get all journal entries"""
    db_session = get_session(engine)
    try:
        transactions = db_session.query(Transaction).filter(
            Transaction.transaction_type == 'Journal'
        ).order_by(Transaction.date.desc()).all()
        
        result = []
        for txn in transactions:
            postings = []
            for posting in txn.postings:
                if posting.debit_account_id:
                    postings.append({
                        'account_id': posting.debit_account_id,
                        'account_code': posting.debit_account.account_code,
                        'account_name': posting.debit_account.name,
                        'subsidiary': posting.subsidiary,
                        'amount': float(posting.amount),
                        'type': 'debit'
                    })
                if posting.credit_account_id:
                    postings.append({
                        'account_id': posting.credit_account_id,
                        'account_code': posting.credit_account.account_code,
                        'account_name': posting.credit_account.name,
                        'subsidiary': posting.subsidiary,
                        'amount': float(posting.amount),
                        'type': 'credit'
                    })
            
            result.append({
                'id': txn.id,
                'date': txn.date.isoformat(),
                'description': txn.description,
                'reference': txn.reference,
                'payable_name': txn.payable_name,
                'check_number': txn.check_number,
                'postings': postings,
                'created_by': txn.created_by_user.username if txn.created_by_user else 'Unknown',
                'is_approved': txn.is_approved
            })
        
        return jsonify(result)
    finally:
        db_session.close()


@app.route('/api/journal', methods=['POST'])
@login_required
@permission_required('create')
def create_journal_entry():
    """Create a manual journal entry"""
    data = request.json
    db_session = get_session(engine)
    try:
        # Calculate total debit amount for figures
        total_debit = sum(posting['amount'] for posting in data['postings'] if posting['type'] == 'debit')
        
        # Create transaction with voucher fields
        transaction = Transaction(
            date=datetime.strptime(data['date'], '%Y-%m-%d').date(),
            description=data['description'],
            reference=data.get('reference', ''),
            transaction_type='Journal',
            payable_name=data.get('payable_name', ''),
            check_number=data.get('check_number', ''),
            figures=total_debit,
            amount_in_words=number_to_words(total_debit) + ' pesos' if total_debit else '',
            created_by=session['user_id']
        )
        db_session.add(transaction)
        db_session.flush()  # Get the transaction ID
        
        # Create postings
        for posting_data in data['postings']:
            posting = Posting(
                transaction_id=transaction.id,
                debit_account_id=posting_data['account_id'] if posting_data['type'] == 'debit' else None,
                credit_account_id=posting_data['account_id'] if posting_data['type'] == 'credit' else None,
                amount=posting_data['amount'],
                subsidiary=posting_data.get('subsidiary', '')
            )
            db_session.add(posting)
        
        db_session.commit()
        
        # Log audit event
        log_audit_event(
            db_session, session['user_id'], 'create', 'transactions', transaction.id,
            new_values=json.dumps(data),
            ip_address=request.remote_addr
        )
        
        app.logger.info(f"Journal entry {transaction.id} created by user {session['username']}")
        return jsonify({'message': 'Journal entry created successfully', 'id': transaction.id})
    except Exception as e:
        db_session.rollback()
        app.logger.error(f"Error creating journal entry: {e}")
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


# ==================== DASHBOARD ====================

@app.route('/api/dashboard')
@login_required
def dashboard():
    """Get dashboard data"""
    db_session = get_session(engine)
    try:
        # Get account counts by type
        asset_count = db_session.query(Account).filter(Account.type == 'Asset').count()
        liability_count = db_session.query(Account).filter(Account.type == 'Liability').count()
        equity_count = db_session.query(Account).filter(Account.type == 'Equity').count()
        income_count = db_session.query(Account).filter(Account.type == 'Income').count()
        expense_count = db_session.query(Account).filter(Account.type == 'Expense').count()
        
        # Get recent transactions
        recent_transactions = db_session.query(Transaction).order_by(Transaction.date.desc()).limit(5).all()
        
        # Get current user info
        current_user = get_current_user()
        
        return jsonify({
            'accounts': {
                'assets': asset_count,
                'liabilities': liability_count,
                'equity': equity_count,
                'income': income_count,
                'expenses': expense_count
            },
            'recent_transactions': [{
                'id': t.id,
                'date': t.date.isoformat(),
                'description': t.description,
                'amount': float(t.figures) if t.figures else 0.0
            } for t in recent_transactions],
            'user': {
                'username': current_user.username,
                'full_name': current_user.full_name,
                'role': current_user.role
            } if current_user else None
        })
    finally:
        db_session.close()


# ==================== HELPER FUNCTIONS ====================

def number_to_words(amount):
    """Convert number to words"""
    if amount == 0:
        return "zero"
    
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


# ==================== ERROR HANDLERS ====================

@app.errorhandler(401)
def unauthorized(error):
    return jsonify({'error': 'Authentication required'}), 401


@app.errorhandler(403)
def forbidden(error):
    return jsonify({'error': 'Insufficient permissions'}), 403


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Resource not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    app.logger.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    # Production configuration
    port = int(os.getenv('PORT', 5001))
    debug = os.getenv('FLASK_ENV') == 'development'
    
    if debug:
        app.logger.warning("Running in development mode - NOT FOR PRODUCTION!")
        app.run(host='0.0.0.0', port=port, debug=True)
    else:
        app.logger.info("Starting DELODUR CORPORATION Accounting System (Production Mode)")
        # In production, use a WSGI server like Gunicorn
        app.run(host='127.0.0.1', port=port, debug=False)
