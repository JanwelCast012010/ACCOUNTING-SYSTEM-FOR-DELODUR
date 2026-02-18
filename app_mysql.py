"""
Full Accounting System - Flask Backend with MySQL
Enhanced to save voucher fields properly
"""
import warnings
try:
    from cryptography.utils import CryptographyDeprecationWarning
    warnings.filterwarnings('ignore', category=CryptographyDeprecationWarning, message='.*ARC4.*')
except ImportError:
    pass

from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_file, Response
from datetime import datetime, date, timedelta
import queue
import threading
import pandas as pd
import openpyxl
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import os
from functools import wraps
from models_mysql import (
    init_db, get_session, get_mysql_engine, Account, Transaction, Posting, Customer, User, Company, create_transaction
)
from sqlalchemy import func, or_, and_, select, insert, delete, text
from sqlalchemy.orm import joinedload

app = Flask(__name__)
app.config['JSON_SORT_KEYS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production-2024'

# Create uploads directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize database
engine = init_db()

# Server-Sent Events: notify all connected clients when data changes (so they refetch without reload)
_sse_subscribers = []
_sse_lock = threading.Lock()

def notify_data_changed():
    """Call after any create/update/delete so other users' pages refetch data."""
    with _sse_lock:
        for q in list(_sse_subscribers):
            try:
                q.put_nowait('data_changed')
            except Exception:
                pass

# Create default users if they don't exist
def create_default_users():
    """Create default users if they don't exist"""
    db_session = get_session(engine)
    try:
        if db_session.query(User).count() == 0:
            # Create default MANAGER user
            manager = User(
                username='manager',
                password_hash=generate_password_hash('manager123'),
                full_name='System Manager',
                role='MANAGER',
                email='manager@delodur.com',
                is_active=True
            )
            db_session.add(manager) 
            
            # Create default ACCOUNTING user
            accounting = User(
                username='accounting',
                password_hash=generate_password_hash('accounting123'),
                full_name='Accounting Staff',
                role='ACCOUNTING',
                email='accounting@delodur.com',
                is_active=True
            )
            db_session.add(accounting)
            
            db_session.commit()
            print("Created default users: manager/manager123, accounting/accounting123")
    except Exception as e:
        db_session.rollback()
        print(f"Error creating default users: {e}")
    finally:
        db_session.close()

# Run on startup
create_default_users()

# Authentication decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('login_page'))
            if session.get('user_role') != role and session.get('user_role') != 'MANAGER':
                return jsonify({'error': 'Insufficient permissions'}), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def get_current_company_id():
    """Current company for this request (session). Default 1 = Delodur Corporation."""
    return session.get('company_id', 1)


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
        return str(int(amount))


# ==================== MAIN ROUTES ====================

@app.route('/login')
def login_page():
    """Login page"""
    return render_template('login.html')

@app.route('/')
@login_required
def index():
    """Main app (dashboard by default)"""
    return render_template('index.html')

@app.route('/dashboard')
@app.route('/accounts')
@app.route('/customers')
@app.route('/disbursement')
@app.route('/receipts')
@app.route('/purchases')
@app.route('/journal-book')
@app.route('/sales-book')
@app.route('/transactions')
@app.route('/reports')
@app.route('/import')
@app.route('/users')
@app.route('/company-management')
@app.route('/align-2307')
@app.route('/about')
@login_required
def app_page():
    """Same app shell for all section URLs (URL path is read by frontend)."""
    return render_template('index.html')

@app.route('/favicon.ico')
def favicon():
    """Favicon route to prevent 404 errors"""
    return '', 204


@app.route('/api/forms/2307')
@login_required
def serve_2307_pdf():
    """Serve page 1 only of the official BIR 2307 PDF for use as template in the modal."""
    pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '2307 Jan 2018 ENCS v3.pdf')
    if not os.path.isfile(pdf_path):
        return jsonify({'error': '2307 form PDF not found'}), 404
    try:
        from pypdf import PdfReader, PdfWriter
        reader = PdfReader(pdf_path)
        if len(reader.pages) == 0:
            return jsonify({'error': '2307 PDF has no pages'}), 404
        writer = PdfWriter()
        writer.add_page(reader.pages[0])
        from io import BytesIO
        buf = BytesIO()
        writer.write(buf)
        buf.seek(0)
        return send_file(buf, mimetype='application/pdf', as_attachment=False, download_name='BIR-2307-page1.pdf')
    except ImportError:
        return send_file(pdf_path, mimetype='application/pdf', as_attachment=False)

# ==================== AUTHENTICATION ====================

@app.route('/api/login', methods=['POST'])
def login():
    """User login"""
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    
    db_session = get_session(engine)
    try:
        user = db_session.query(User).filter(
            User.username == username,
            User.is_active == True
        ).first()
        
        if user and check_password_hash(user.password_hash, password):
            # Update last login timestamp in database
            user.last_login = datetime.utcnow()
            user.updated_at = datetime.utcnow()  # Update the updated_at timestamp
            db_session.flush()  # Ensure data is written before commit
            db_session.commit()
            
            # Refresh user object to get latest data from database
            db_session.refresh(user)
            
            # Set session
            session['user_id'] = user.id
            session['username'] = user.username
            session['user_role'] = user.role
            session['full_name'] = user.full_name
            session['company_id'] = 1  # Default: Delodur Corporation
            
            return jsonify({
                'message': 'Login successful',
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'full_name': user.full_name,
                    'role': user.role,
                    'last_login': user.last_login.isoformat() if user.last_login else None
                }
            }), 200
        else:
            return jsonify({'error': 'Invalid username or password'}), 401
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        db_session.close()

@app.route('/api/logout', methods=['POST'])
def logout():
    """User logout"""
    session.clear()
    return jsonify({'message': 'Logged out successfully'}), 200

@app.route('/api/current-user', methods=['GET'])
@login_required
def get_current_user():
    """Get current logged in user"""
    return jsonify({
        'id': session.get('user_id'),
        'username': session.get('username'),
        'full_name': session.get('full_name'),
        'role': session.get('user_role')
    }), 200


@app.route('/api/about/documentation', methods=['GET'])
@login_required
def get_about_documentation():
    """Serve system documentation for the About page"""
    doc_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'SYSTEM_DOCUMENTATION.md')
    try:
        if os.path.isfile(doc_path):
            with open(doc_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return jsonify({'content': content}), 200
        return jsonify({'content': 'Documentation file not found.'}), 200
    except Exception as e:
        return jsonify({'content': f'Could not load documentation: {str(e)}'}), 200


# ==================== COMPANY (MULTI-TENANT) ====================

@app.route('/api/companies', methods=['GET'])
@login_required
def list_companies():
    """List all companies for dropdown"""
    db_session = get_session(engine)
    try:
        companies = db_session.query(Company).order_by(Company.name).all()
        return jsonify([{'id': c.id, 'name': c.name} for c in companies]), 200
    finally:
        db_session.close()


@app.route('/api/company/current', methods=['GET'])
@login_required
def get_current_company():
    """Get current selected company (id and name)"""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        company = db_session.query(Company).filter(Company.id == cid).first()
        if not company:
            return jsonify({'id': 1, 'name': 'Delodur Corporation'}), 200
        return jsonify({'id': company.id, 'name': company.name}), 200
    finally:
        db_session.close()


@app.route('/api/company', methods=['POST'])
@login_required
def set_current_company():
    """Set current company (store in session)"""
    data = request.json or {}
    company_id = data.get('company_id')
    if company_id is None:
        return jsonify({'error': 'company_id required'}), 400
    db_session = get_session(engine)
    try:
        company = db_session.query(Company).filter(Company.id == company_id).first()
        if not company:
            return jsonify({'error': 'Company not found'}), 404
        session['company_id'] = company.id
        return jsonify({'id': company.id, 'name': company.name}), 200
    finally:
        db_session.close()


@app.route('/api/company/details', methods=['GET'])
@login_required
def get_company_details():
    """Get current company's profile details (name, address, TIN, etc.)."""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        company = db_session.query(Company).filter(Company.id == cid).first()
        if not company:
            company = db_session.query(Company).filter(Company.id == 1).first()
        if not company:
            return jsonify({'error': 'Company not found'}), 404
        return jsonify({
            'id': company.id,
            'name': company.name or '',
            'address': getattr(company, 'address', None) or '',
            'tin': getattr(company, 'tin', None) or '',
            'zip_code': getattr(company, 'zip_code', None) or '',
            'authorized_representative': getattr(company, 'authorized_representative', None) or '',
            'authorized_representative_position': getattr(company, 'authorized_representative_position', None) or '',
            'authorized_representative_tin': getattr(company, 'authorized_representative_tin', None) or ''
        }), 200
    finally:
        db_session.close()


@app.route('/api/company/details', methods=['POST'])
@login_required
def update_company_details():
    """Update current company's profile details (MANAGER only)."""
    if session.get('user_role') != 'MANAGER':
        return jsonify({'error': 'Insufficient permissions'}), 403

    cid = get_current_company_id()
    data = request.json or {}
    db_session = get_session(engine)
    try:
        company = db_session.query(Company).filter(Company.id == cid).first()
        if not company:
            return jsonify({'error': 'Company not found'}), 404

        # Core fields
        if 'name' in data:
            name = (data.get('name') or '').strip()
            if not name:
                return jsonify({'error': 'Company name is required'}), 400
            company.name = name

        # Optional profile fields
        for key in [
            'address',
            'tin',
            'zip_code',
            'authorized_representative',
            'authorized_representative_position',
            'authorized_representative_tin'
        ]:
            if key in data:
                setattr(company, key, (data.get(key) or '').strip())

        db_session.commit()
        notify_data_changed()
        return jsonify({'message': 'Company updated'}), 200
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        db_session.close()


# ==================== USER MANAGEMENT ====================

@app.route('/api/users', methods=['GET'])
@login_required
def get_users():
    """Get all users (MANAGER only)"""
    if session.get('user_role') != 'MANAGER':
        return jsonify({'error': 'Insufficient permissions'}), 403
    
    db_session = get_session(engine)
    try:
        users = db_session.query(User).order_by(User.created_at.desc()).all()
        return jsonify([{
            'id': u.id,
            'username': u.username,
            'full_name': u.full_name,
            'role': u.role,
            'email': u.email,
            'is_active': u.is_active,
            'last_login': u.last_login.isoformat() if u.last_login else None,
            'created_at': u.created_at.isoformat()
        } for u in users]), 200
    finally:
        db_session.close()

@app.route('/api/users', methods=['POST'])
@login_required
def create_user():
    """Create a new user (MANAGER only)"""
    if session.get('user_role') != 'MANAGER':
        return jsonify({'error': 'Insufficient permissions'}), 403
    
    data = request.json
    db_session = get_session(engine)
    try:
        # Check if username already exists
        existing = db_session.query(User).filter(User.username == data['username']).first()
        if existing:
            return jsonify({'error': 'Username already exists'}), 400
        
        user = User(
            username=data['username'],
            password_hash=generate_password_hash(data['password']),
            full_name=data['full_name'],
            role=data['role'],  # MANAGER or ACCOUNTING
            email=data.get('email'),
            is_active=data.get('is_active', True),
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db_session.add(user)
        db_session.flush()  # Get the user ID
        db_session.commit()
        
        # Refresh to get all saved data from database
        db_session.refresh(user)
        
        return jsonify({
            'id': user.id,
            'username': user.username,
            'full_name': user.full_name,
            'role': user.role,
            'email': user.email,
            'is_active': user.is_active,
            'created_at': user.created_at.isoformat()
        }), 201
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()

@app.route('/api/users/<int:user_id>', methods=['PUT'])
@login_required
def update_user(user_id):
    """Update a user (MANAGER only)"""
    if session.get('user_role') != 'MANAGER':
        return jsonify({'error': 'Insufficient permissions'}), 403
    
    data = request.json
    db_session = get_session(engine)
    try:
        user = db_session.query(User).get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        if 'username' in data:
            if data['username'] != user.username:
                existing = db_session.query(User).filter(User.username == data['username']).first()
                if existing:
                    return jsonify({'error': 'Username already exists'}), 400
            user.username = data['username']
        
        if 'password' in data and data['password']:
            user.password_hash = generate_password_hash(data['password'])
        
        if 'full_name' in data:
            user.full_name = data['full_name']
        
        if 'role' in data:
            user.role = data['role']
        
        if 'email' in data:
            user.email = data['email']
        
        if 'is_active' in data:
            user.is_active = data['is_active']
        
        # Update the updated_at timestamp
        user.updated_at = datetime.utcnow()
        
        db_session.flush()
        db_session.commit()
        
        # Refresh to get all saved data from database
        db_session.refresh(user)
        
        return jsonify({
            'id': user.id,
            'username': user.username,
            'full_name': user.full_name,
            'role': user.role,
            'email': user.email,
            'is_active': user.is_active,
            'updated_at': user.updated_at.isoformat()
        }), 200
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()

@app.route('/api/users/<int:user_id>', methods=['DELETE'])
@login_required
def delete_user(user_id):
    """Delete a user (MANAGER only)"""
    if session.get('user_role') != 'MANAGER':
        return jsonify({'error': 'Insufficient permissions'}), 403
    
    db_session = get_session(engine)
    try:
        user = db_session.query(User).get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        if user.id == session.get('user_id'):
            return jsonify({'error': 'Cannot delete your own account'}), 400
        
        db_session.delete(user)
        db_session.commit()
        
        return jsonify({'message': 'User deleted successfully'}), 200
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


# ==================== SERVER-SENT EVENTS (real-time data-changed push) ====================

@app.route('/api/events')
@login_required
def sse_events():
    """Stream 'data_changed' to clients when anyone creates/updates/deletes data. Client refetches current view."""
    def generate():
        q = queue.Queue()
        with _sse_lock:
            _sse_subscribers.append(q)
        try:
            while True:
                try:
                    msg = q.get(timeout=30)
                    yield f"data: {msg}\n\n"
                except queue.Empty:
                    yield ": keepalive\n\n"
        finally:
            with _sse_lock:
                if q in _sse_subscribers:
                    _sse_subscribers.remove(q)
    return Response(
        generate(),
        mimetype='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no', 'Connection': 'keep-alive'}
    )


# ==================== ACCOUNTS ====================

@app.route('/api/accounts', methods=['GET'])
@login_required
def get_accounts():
    """Get all accounts for current company"""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        accounts = db_session.query(Account).filter(
            (Account.company_id == cid) | (Account.company_id == None)
        ).order_by(Account.account_code).all()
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
def create_account():
    """Create a new account for current company"""
    data = request.json
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        account = Account(
            company_id=cid,
            account_code=data['account_code'],
            name=data['name'],
            type=data['type'],
            parent_id=data.get('parent_id'),
            balance=data.get('balance', 0.0)
        )
        db_session.add(account)
        db_session.commit()
        notify_data_changed()
        return jsonify({'message': 'Account created successfully', 'id': account.id})
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


@app.route('/api/accounts/<int:account_id>', methods=['PUT'])
@login_required
def update_account(account_id):
    """Update an account"""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        account = db_session.query(Account).filter(
            Account.id == account_id,
            (Account.company_id == cid) | (Account.company_id == None)
        ).first()
        if not account:
            return jsonify({'error': 'Account not found'}), 404
        
        data = request.json
        if 'account_code' in data:
            account.account_code = data['account_code']
        if 'name' in data:
            account.name = data['name']
        if 'type' in data:
            account.type = data['type']
        
        db_session.commit()
        notify_data_changed()
        return jsonify({
            'id': account.id,
            'account_code': account.account_code,
            'name': account.name,
            'type': account.type,
            'balance': account.balance
        })
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


@app.route('/api/accounts/<int:account_id>', methods=['DELETE'])
@login_required
def delete_account(account_id):
    """Delete an account. Removes subsidiary links first to satisfy foreign key."""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        account = db_session.query(Account).filter(
            Account.id == account_id,
            (Account.company_id == cid) | (Account.company_id == None)
        ).first()
        if not account:
            return jsonify({'error': 'Account not found'}), 404
        
        # Remove account_subsidiary_links so FK constraint does not block account delete
        try:
            db_session.execute(
                text("DELETE FROM account_subsidiary_links WHERE account_id = :aid"),
                {"aid": account_id}
            )
        except Exception:
            pass  # Table may not exist in some DBs
        db_session.delete(account)
        db_session.commit()
        notify_data_changed()
        return jsonify({'message': 'Account deleted successfully'})
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


@app.route('/api/accounts/delete-all', methods=['DELETE'])
@login_required
def delete_all_accounts():
    """Delete all accounts for current company. Fails if any account has transactions (postings)."""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        # Accounts to delete: current company or legacy (NULL)
        account_ids_subq = db_session.query(Account.id).filter(
            (Account.company_id == cid) | (Account.company_id == None)
        ).subquery()
        # Check if any postings reference these accounts
        has_postings = db_session.query(Posting.id).filter(
            or_(
                Posting.debit_account_id.in_(select(account_ids_subq.c.id)),
                Posting.credit_account_id.in_(select(account_ids_subq.c.id))
            )
        ).limit(1).first()
        if has_postings:
            return jsonify({
                'error': 'Cannot delete accounts that have transactions. Delete or clear General Ledger entries first, then try again.'
            }), 400
        # Remove account_subsidiary_links for these accounts so FK constraint does not block delete
        try:
            db_session.execute(
                text("""
                    DELETE al FROM account_subsidiary_links al
                    INNER JOIN accounts a ON al.account_id = a.id
                    WHERE a.company_id = :cid OR a.company_id IS NULL
                """),
                {"cid": cid}
            )
        except Exception:
            pass  # Table may not exist in some DBs
        db_session.query(Account).filter(
            (Account.company_id == cid) | (Account.company_id == None)
        ).delete(synchronize_session=False)
        db_session.commit()
        notify_data_changed()
        return jsonify({'message': 'All accounts deleted successfully'})
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


# ==================== CUSTOMERS ====================

@app.route('/api/customers', methods=['GET'])
@login_required
def get_customers():
    """Get all customers for current company"""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        customers = db_session.query(Customer).filter(
            (Customer.company_id == cid) | (Customer.company_id == None)
        ).order_by(Customer.code).all()
        result = []
        for c in customers:
            result.append({
                'id': c.id,
                'code': c.code or '',
                'name': c.name,
                'tin': c.tin or '',
                'email': c.email,
                'phone': c.phone,
                'address': c.address,
                'zip_code': getattr(c, 'zip_code', None) or '',
                'credit_limit': float(c.credit_limit),
                'balance': float(c.balance)
            })
        return jsonify(result)
    finally:
        db_session.close()


@app.route('/api/customers', methods=['POST'])
@login_required
def create_customer():
    """Create a new customer for current company"""
    data = request.json
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        if data.get('code'):
            # Only require code unique within current company (same code allowed in different companies)
            existing = db_session.query(Customer).filter(
                Customer.company_id == cid,
                Customer.code == data['code']
            ).first()
            if existing:
                return jsonify({'error': 'Customer code already exists in this company'}), 400
        
        customer = Customer(
            company_id=cid,
            code=data.get('code'),
            name=data['name'],
            tin=data.get('tin'),
            email=data.get('email'),
            phone=data.get('phone'),
            address=data.get('address'),
            zip_code=data.get('zip_code') or None,
            credit_limit=data.get('credit_limit', 0.0)
        )
        db_session.add(customer)
        db_session.commit()
        return jsonify({'message': 'Customer created successfully', 'id': customer.id})
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


@app.route('/api/customers/<int:customer_id>', methods=['PUT'])
@login_required
def update_customer(customer_id):
    """Update a customer"""
    data = request.json
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        customer = db_session.query(Customer).filter(
            Customer.id == customer_id,
            (Customer.company_id == cid) | (Customer.company_id == None)
        ).first()
        if not customer:
            return jsonify({'error': 'Customer not found'}), 404
        
        if data.get('code') and data['code'] != customer.code:
            # Only require code unique within current company (same code allowed in different companies)
            existing = db_session.query(Customer).filter(
                Customer.company_id == cid,
                Customer.code == data['code']
            ).first()
            if existing:
                return jsonify({'error': 'Customer code already exists in this company'}), 400
        
        # Update fields
        if 'code' in data:
            customer.code = data['code']
        if 'name' in data:
            customer.name = data['name']
        if 'email' in data:
            customer.email = data.get('email')
        if 'phone' in data:
            customer.phone = data.get('phone')
        if 'address' in data:
            customer.address = data.get('address')
        if 'zip_code' in data:
            customer.zip_code = data.get('zip_code') or None
        if 'credit_limit' in data:
            customer.credit_limit = data.get('credit_limit', 0.0)
        if 'tin' in data:
            customer.tin = data.get('tin')
        
        customer.updated_at = datetime.utcnow()
        db_session.commit()
        
        return jsonify({
            'id': customer.id,
            'code': customer.code,
            'name': customer.name,
            'tin': customer.tin or '',
            'email': customer.email,
            'phone': customer.phone,
            'address': customer.address,
            'zip_code': getattr(customer, 'zip_code', None) or '',
            'credit_limit': float(customer.credit_limit),
            'balance': float(customer.balance)
        }), 200
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


@app.route('/api/customers/<int:customer_id>', methods=['DELETE'])
@login_required
def delete_customer(customer_id):
    """Delete a customer"""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        customer = db_session.query(Customer).filter(
            Customer.id == customer_id,
            (Customer.company_id == cid) | (Customer.company_id == None)
        ).first()
        if not customer:
            return jsonify({'error': 'Customer not found'}), 404
        
        db_session.delete(customer)
        db_session.commit()
        
        return jsonify({'message': 'Customer deleted successfully'}), 200
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


# ==================== JOURNAL ENTRIES ====================

@app.route('/api/journal', methods=['GET'])
@login_required
def get_journal_entries():
    """Get all journal entries for current company, optionally filtered by document_type"""
    document_type = request.args.get('document_type', None)
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        query = db_session.query(Transaction).filter(
            Transaction.transaction_type == 'Journal',
            (Transaction.company_id == cid) | (Transaction.company_id == None)
        )
        if document_type:
            query = query.filter(Transaction.document_type == document_type)
        transactions = query.order_by(Transaction.id.desc()).all()
        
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
                'document_type': txn.document_type,
                'payable_name': txn.payable_name,
                'check_number': txn.check_number,
                'figures': float(txn.figures) if txn.figures is not None else None,
                'amount_in_words': txn.amount_in_words or '',
                'postings': postings,
                'created_by': txn.created_by
            })
        
        return jsonify(result)
    finally:
        db_session.close()


@app.route('/api/journal/next-doc-number', methods=['GET'])
@login_required
def get_next_doc_number():
    """Get the next document number (CV/OR/PO/JV) for current company"""
    import re
    document_type = request.args.get('document_type', 'CV')
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        all_transactions = db_session.query(Transaction).filter(
            Transaction.transaction_type == 'Journal',
            Transaction.document_type == document_type,
            (Transaction.company_id == cid) | (Transaction.company_id == None)
        ).order_by(Transaction.id.desc()).all()
        
        print(f"=== QUERY RESULTS for {document_type} ===")
        print(f"Total {document_type} transactions found: {len(all_transactions)}")
        
        # Also verify we can see transaction IDs
        if all_transactions:
            transaction_ids = [txn.id for txn in all_transactions]
            print(f"Transaction IDs found: {sorted(transaction_ids)}")
            print(f"Highest transaction ID: {max(transaction_ids)}")
            print(f"Lowest transaction ID: {min(transaction_ids)}")
        
        max_number = 0
        # More flexible pattern: matches CV-15, CV-015, CV - 15, etc.
        prefix = document_type
        doc_pattern = re.compile(rf'{prefix}\s*-\s*(\d+)', re.IGNORECASE)
        
        found_references = []
        matched_numbers = []
        all_refs_debug = []
        
        # Check ALL transactions, not just those with non-empty references
        for txn in all_transactions:
            ref_str = str(txn.reference).strip() if txn.reference else ''
            all_refs_debug.append({
                'id': txn.id,
                'reference': ref_str,
                'date': str(txn.date) if txn.date else ''
            })
            
            if ref_str:
                found_references.append(ref_str)
                # Try to match document pattern in the reference
                match = doc_pattern.search(ref_str)
                if match:
                    number = int(match.group(1))
                    matched_numbers.append(number)
                    if number > max_number:
                        max_number = number
                        print(f"✅ Found {document_type} number {number} in transaction {txn.id} with reference: '{ref_str}'")
                else:
                    # Log non-matching references that might be this document type
                    if prefix in ref_str.upper() or ref_str.upper().startswith(prefix):
                        print(f"⚠️ Transaction {txn.id} has reference '{ref_str}' but didn't match {document_type} pattern")
        
        # Debug logging
        print(f"=== {document_type} NUMBER DETECTION SUMMARY ===")
        print(f"Total transactions: {len(all_transactions)}")
        print(f"All references found: {found_references}")
        print(f"Matched {document_type} numbers: {sorted(matched_numbers) if matched_numbers else 'NONE'}")
        print(f"Max {document_type} number found: {max_number}")
        print(f"All transaction details (showing all):")
        for ref_info in all_refs_debug:
            ref = ref_info['reference']
            has_doc = prefix in ref.upper() if ref else False
            match_result = doc_pattern.search(ref) if ref else None
            match_num = int(match_result.group(1)) if match_result else None
            print(f"  Transaction {ref_info['id']}: reference='{ref}', date={ref_info['date']}, has_{document_type.lower()}={has_doc}, matched={match_result is not None}, number={match_num}")
        
        # Also check if there are any document numbers stored with leading zeros that we might have missed
        # Check for CV-001, OR-001, etc. format explicitly
        explicit_doc_pattern = re.compile(rf'^{prefix}-0*(\d+)$', re.IGNORECASE)
        for ref in found_references:
            explicit_match = explicit_doc_pattern.match(ref.strip())
            if explicit_match:
                explicit_num = int(explicit_match.group(1))
                if explicit_num > max_number:
                    max_number = explicit_num
                    print(f"✅ Found {document_type} number {explicit_num} using explicit pattern from: '{ref}'")
        
        # CRITICAL FIX: The frontend displays document numbers based on transaction.id, not reference field
        # So we need to check transaction IDs as well, and use the maximum of both
        # This handles cases where reference field wasn't saved correctly (which is the current issue)
        transaction_ids = [txn.id for txn in all_transactions]
        max_id_from_transactions = 0
        if transaction_ids:
            max_id_from_transactions = max(transaction_ids)
            print(f"Highest transaction ID: {max_id_from_transactions}")
            print(f"Max {document_type} number from reference field: {max_number}")
            
            # Use the maximum of both: reference field document numbers OR transaction IDs
            # This ensures we get the correct next document number regardless of which is higher
            if max_id_from_transactions > max_number:
                print(f"✅ Transaction ID {max_id_from_transactions} is higher than reference field max ({max_number})")
                print(f"   Using transaction ID as {document_type} number (UI displays {prefix}{str(max_id_from_transactions).zfill(3)})")
                max_number = max_id_from_transactions
            else:
                print(f"✅ Reference field {document_type} number {max_number} is higher than transaction ID {max_id_from_transactions}")
                print(f"   Using reference field value")
        
        # Next document number is max + 1, starting from {prefix}-001 if none exist
        next_number = max_number + 1
        next_doc = f"{prefix}-{str(next_number).zfill(3)}"
        
        print(f"=== FINAL RESULT ===")
        print(f"Max {document_type} number found: {max_number}")
        print(f"Next {document_type} number will be: {next_doc}")
        print(f"===================")
        
        return jsonify({
            'next_number': next_doc,
            'debug': {
                'total_transactions': len(all_transactions),
                'transactions_with_refs': len(found_references),
                'found_references': found_references[:20],  # Show more references
                'matched_numbers': sorted(matched_numbers) if matched_numbers else [],
                'max_number': max_number,
                'sample_transactions': all_refs_debug[:10]  # Show sample of all transactions
            }
        })
    except Exception as e:
        import traceback
        print(f"Error getting next CV number: {e}")
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 500
    finally:
        db_session.close()


@app.route('/api/journal/<int:entry_id>', methods=['GET'])
@login_required
def get_journal_entry(entry_id):
    """Get a specific journal entry by ID (current company)"""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        transaction = db_session.query(Transaction).filter(
            Transaction.id == entry_id,
            Transaction.transaction_type == 'Journal',
            (Transaction.company_id == cid) | (Transaction.company_id == None)
        ).first()
        
        if not transaction:
            return jsonify({'error': 'Journal entry not found'}), 404
        
        postings = []
        for posting in transaction.postings:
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
        
        result = {
            'id': transaction.id,
            'date': transaction.date.isoformat(),
            'description': transaction.description,
            'reference': transaction.reference,
            'document_type': transaction.document_type,
            'payable_name': transaction.payable_name or '',
            'check_number': transaction.check_number or '',
            'figures': float(transaction.figures) if transaction.figures is not None else None,
            'amount_in_words': transaction.amount_in_words or '',
            'postings': postings,
            'created_by': transaction.created_by
        }
        
        return jsonify(result)
    finally:
        db_session.close()


# Account codes that indicate withholding tax (show Print 2307 for entries using these)
WITHHOLDING_ACCOUNT_CODES = {'20204', '20205', '20206', '20207', '20208', '20209', '20210'}


def _get_2307_data(entry_id):
    """Return BIR 2307 data dict for a journal entry, or None if not found. Caller must have db_session in scope or pass."""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        transaction = db_session.query(Transaction).filter(
            Transaction.id == entry_id,
            Transaction.transaction_type == 'Journal',
            (Transaction.company_id == cid) | (Transaction.company_id == None)
        ).options(
            joinedload(Transaction.postings).joinedload(Posting.credit_account),
            joinedload(Transaction.postings).joinedload(Posting.debit_account),
        ).first()
        if not transaction:
            return None

        tax_withheld = 0.0
        income_amount = float(transaction.figures) if transaction.figures is not None else 0.0
        if not income_amount:
            for p in transaction.postings:
                if p.debit_account_id and float(p.amount or 0):
                    income_amount += float(p.amount)

        for posting in transaction.postings:
            if posting.credit_account_id and posting.credit_account:
                code = (posting.credit_account.account_code or '').strip()
                if code in WITHHOLDING_ACCOUNT_CODES:
                    tax_withheld += float(posting.amount or 0)

        txn_date = transaction.date
        year = txn_date.year
        month = txn_date.month
        if month <= 3:
            qstart, qend = 1, 3
            month_in_q = month
        elif month <= 6:
            qstart, qend = 4, 6
            month_in_q = month - 3
        elif month <= 9:
            qstart, qend = 7, 9
            month_in_q = month - 6
        else:
            qstart, qend = 10, 12
            month_in_q = month - 9
        from datetime import date as date_type
        from calendar import monthrange
        period_from = date_type(year, qstart, 1)
        _, last_day = monthrange(year, qend)
        period_to = date_type(year, qend, last_day)

        payee_name = (transaction.payable_name or '').strip()
        payee_tin = ''
        payee_address = ''
        if payee_name:
            cust = db_session.query(Customer).filter(
                (Customer.company_id == cid) | (Customer.company_id == None),
                Customer.name.ilike(f'%{payee_name}%')
            ).first()
            if not cust and len(payee_name) >= 2:
                cust = db_session.query(Customer).filter(
                    (Customer.company_id == cid) | (Customer.company_id == None),
                    Customer.name.ilike(f'{payee_name}%')
                ).first()
            if cust:
                payee_tin = (cust.tin or '').strip()
                payee_address = (cust.address or '').strip()

        company = db_session.query(Company).filter(Company.id == cid).first()
        payor_name = (company.name or '') if company else ''
        payor_tin = getattr(company, 'tin', None) or ''
        payor_address = getattr(company, 'address', None) or ''

        month1 = income_amount if month_in_q == 1 else 0
        month2 = income_amount if month_in_q == 2 else 0
        month3 = income_amount if month_in_q == 3 else 0

        return {
            'period_from': period_from.isoformat(),
            'period_to': period_to.isoformat(),
            'payee': {'name': payee_name, 'tin': payee_tin, 'address': payee_address},
            'payor': {'name': payor_name, 'tin': payor_tin, 'address': payor_address},
            'rows': [{
                'income_payment_type': 'Payment for Supplier of Goods',
                'atc': 'WC 158',
                'month1': month1,
                'month2': month2,
                'month3': month3,
                'total': income_amount,
                'tax_withheld': tax_withheld
            }],
            'reference': transaction.reference or f'CV-{str(transaction.id).zfill(3)}'
        }
    finally:
        db_session.close()


@app.route('/api/journal/<int:entry_id>/2307', methods=['GET'])
@login_required
def get_journal_entry_2307(entry_id):
    """Get BIR 2307 pre-fill data for a journal entry (Certificate of Creditable Tax Withheld at Source)."""
    data = _get_2307_data(entry_id)
    if data is None:
        return jsonify({'error': 'Journal entry not found'}), 404
    return jsonify(data)


# --- BIR Form 2307: coordinate-based text overlay on scanned PDF ---
# The form PDF is 612 x 936 pt (taller than Letter 612x792). Overlay must match to avoid top cutoff.
BIR_2307_PAGE_SIZE = (612, 936)  # width, height in pt

_DEFAULT_2307_COORDS = {
    'period_from': (280, 720), 'period_to': (380, 720),
    'payee_tin': (120, 678), 'payee_tin_char_spacing': 8.5,
    'payee_name': (120, 652), 'payee_address': (120, 626),
    'payor_tin': (120, 558), 'payor_tin_char_spacing': 8.5,
    'payor_name': (120, 532), 'payor_address': (120, 506),
    'row_month1_right': (360, 398), 'row_month2_right': (420, 398),
    'row_month3_right': (480, 398), 'row_total_right': (540, 398),
    'row_tax_withheld_right': (600, 398), 'row_income_type': (72, 398), 'row_atc': (220, 398),
    'font_size': 9, 'tin_font_size': 8,
}


def _load_bir_2307_coords():
    """Load BIR 2307 coordinates from bir_2307_coords.json, fallback to built-in defaults."""
    import json
    coords_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bir_2307_coords.json')
    coords = dict(_DEFAULT_2307_COORDS)
    if os.path.isfile(coords_path):
        try:
            with open(coords_path, 'r', encoding='utf-8') as f:
                raw = json.load(f)
            for k, v in raw.items():
                if k.startswith('_'):
                    continue
                if isinstance(v, list) and len(v) >= 2:
                    coords[k] = (float(v[0]), float(v[1]))
                elif isinstance(v, (int, float)):
                    coords[k] = float(v)
        except Exception as e:
            app.logger.warning('Failed to load bir_2307_coords.json: %s', e)
    return coords


def _parse_coords_dict(raw):
    """Convert raw dict (from JSON) to coords format: tuples for [x,y], floats for scalars."""
    coords = dict(_DEFAULT_2307_COORDS)
    for k, v in (raw or {}).items():
        if k.startswith('_'):
            continue
        if isinstance(v, list) and len(v) >= 2:
            coords[k] = (float(v[0]), float(v[1]))
        elif isinstance(v, (int, float)):
            coords[k] = float(v)
    return coords


def _build_2307_overlay_pdf(data):
    """Build a single-page PDF with only text at BIR_2307_COORDS (no background). Merge this on top of the scanned 2307 PDF."""
    try:
        from io import BytesIO
        from reportlab.pdfgen import canvas

        def _fmt_dt(iso):
            """Format date as 'MM   DD   YYYY' (spaces between parts for BIR form boxes)."""
            if not iso:
                return ''
            try:
                if hasattr(iso, 'strftime'):
                    return iso.strftime('%m   %d   %Y')
                s = str(iso).strip()
                if not s:
                    return ''
                y, m, d = s.split('-')[:3]
                return f'{m}   {d}   {y}'
            except Exception:
                return str(iso) if iso else ''

        def _fmt_num(n):
            if n is None or n == '':
                return ''
            try:
                return '{:,.2f}'.format(float(n))
            except Exception:
                return str(n)

        def _s(s):
            return (s or '').strip()

        coords = _load_bir_2307_coords()
        font_sz = coords.get('font_size', 9)
        tin_font_sz = coords.get('tin_font_size', 8)

        def _draw_tin(canvas_obj, tin_str, base_x, y, char_spacing):
            """Draw TIN character-per-box using monospace and fixed spacing."""
            canvas_obj.setFont('Courier', tin_font_sz)
            for i, ch in enumerate(str(tin_str)[:15]):
                canvas_obj.drawString(base_x + i * char_spacing, y, ch)
            canvas_obj.setFont('Helvetica', font_sz)

        buf = BytesIO()
        c = canvas.Canvas(buf, pagesize=BIR_2307_PAGE_SIZE)
        c.setFont('Helvetica', font_sz)

        payee = data.get('payee') or {}
        payor = data.get('payor') or {}
        rows = data.get('rows') or []
        row = rows[0] if rows else {}

        c.drawString(coords['period_from'][0], coords['period_from'][1], _fmt_dt(data.get('period_from')))
        c.drawString(coords['period_to'][0], coords['period_to'][1], _fmt_dt(data.get('period_to')))

        payee_tin = _s(payee.get('tin'))
        if payee_tin:
            _draw_tin(c, payee_tin, coords['payee_tin'][0], coords['payee_tin'][1],
                      coords.get('payee_tin_char_spacing', 8.5))

        c.drawString(coords['payee_name'][0], coords['payee_name'][1], _s(payee.get('name')))
        c.drawString(coords['payee_address'][0], coords['payee_address'][1], _s(payee.get('address')))

        payor_tin = _s(payor.get('tin'))
        if payor_tin:
            _draw_tin(c, payor_tin, coords['payor_tin'][0], coords['payor_tin'][1],
                      coords.get('payor_tin_char_spacing', 8.5))

        c.drawString(coords['payor_name'][0], coords['payor_name'][1], _s(payor.get('name')))
        c.drawString(coords['payor_address'][0], coords['payor_address'][1], _s(payor.get('address')))
        c.drawString(coords['row_income_type'][0], coords['row_income_type'][1], _s(row.get('income_payment_type')))
        c.drawString(coords['row_atc'][0], coords['row_atc'][1], _s(row.get('atc')))

        # Right-align numeric amounts so they fit in form boxes without truncation
        m1, m2, m3 = _fmt_num(row.get('month1')), _fmt_num(row.get('month2')), _fmt_num(row.get('month3'))
        tot, tax = _fmt_num(row.get('total')), _fmt_num(row.get('tax_withheld'))
        c.drawRightString(coords['row_month1_right'][0], coords['row_month1_right'][1], m1)
        c.drawRightString(coords['row_month2_right'][0], coords['row_month2_right'][1], m2)
        c.drawRightString(coords['row_month3_right'][0], coords['row_month3_right'][1], m3)
        c.drawRightString(coords['row_total_right'][0], coords['row_total_right'][1], tot)
        c.drawRightString(coords['row_tax_withheld_right'][0], coords['row_tax_withheld_right'][1], tax)

        c.showPage()
        c.save()
        buf.seek(0)
        return buf
    except Exception as e:
        app.logger.warning('2307 overlay PDF exception: %s', e)
        return None


@app.route('/api/forms/2307/filled/<int:entry_id>')
@login_required
def serve_2307_filled_pdf(entry_id):
    """Serve BIR Form 2307 PDF: scanned form as background + text overlay at fixed coordinates (print-ready)."""
    data = _get_2307_data(entry_id)
    if data is None:
        return jsonify({'error': 'Journal entry not found'}), 404

    pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '2307 Jan 2018 ENCS v3.pdf')
    if not os.path.isfile(pdf_path):
        return jsonify({'error': '2307 form PDF not found'}), 404

    try:
        from io import BytesIO
        from pypdf import PdfReader, PdfWriter

        reader = PdfReader(pdf_path)
        if len(reader.pages) == 0:
            return jsonify({'error': '2307 PDF has no pages'}), 404

        overlay_buf = _build_2307_overlay_pdf(data)
        if overlay_buf is None:
            return jsonify({'error': 'Failed to generate 2307 overlay'}), 500

        overlay_reader = PdfReader(overlay_buf)
        background_page = reader.pages[0]
        overlay_page = overlay_reader.pages[0]
        background_page.merge_page(overlay_page)

        writer = PdfWriter()
        writer.add_page(background_page)
        buf = BytesIO()
        writer.write(buf)
        buf.seek(0)
        return send_file(buf, mimetype='application/pdf', as_attachment=False, download_name='BIR-2307-filled.pdf')
    except Exception as e:
        app.logger.exception('2307 PDF generation failed')
        return jsonify({'error': 'Failed to generate 2307 PDF', 'detail': str(e)}), 500


def _build_2307_calibration_pdf(coords_override=None):
    """Build a calibration overlay: sample text + coordinate labels + grid + rulers. coords_override: optional dict to use instead of file."""
    try:
        from io import BytesIO
        from reportlab.pdfgen import canvas
        coords = _parse_coords_dict(coords_override) if coords_override else _load_bir_2307_coords()
        font_sz = coords.get('font_size', 9)
        page_w, page_h = BIR_2307_PAGE_SIZE
        grid_major = 72   # 1 inch
        grid_minor = 18   # 1/4 inch

        buf = BytesIO()
        c = canvas.Canvas(buf, pagesize=BIR_2307_PAGE_SIZE)

        # --- Grid: minor (light) and major (darker) lines ---
        c.setLineWidth(0.25)
        for x in range(0, int(page_w) + 1, grid_minor):
            gray = 0.92 if x % grid_major else 0.78
            c.setStrokeColorRGB(gray, gray, gray)
            c.line(x, 0, x, page_h)
        for y in range(0, int(page_h) + 1, grid_minor):
            gray = 0.92 if y % grid_major else 0.78
            c.setStrokeColorRGB(gray, gray, gray)
            c.line(0, y, page_w, y)

        # --- Rulers on all four edges ---
        c.setStrokeColorRGB(0.4, 0.4, 0.4)
        c.setFillColorRGB(0.4, 0.4, 0.4)
        c.setFont('Helvetica', 5)

        # Left ruler (y-axis)
        ruler_w = 28
        c.line(ruler_w, 0, ruler_w, page_h)
        for y in range(0, int(page_h) + 1, grid_minor):
            tick = 2 if y % grid_major else 4
            c.line(ruler_w - tick, y, ruler_w, y)
            if y % grid_major == 0:
                c.drawString(1, y - 1, str(y))

        # Right ruler (y-axis)
        c.line(page_w - ruler_w, 0, page_w - ruler_w, page_h)
        for y in range(0, int(page_h) + 1, grid_minor):
            tick = 2 if y % grid_major else 4
            c.line(page_w - ruler_w, y, page_w - ruler_w + tick, y)
            if y % grid_major == 0:
                c.drawRightString(page_w - 3, y - 1, str(y))

        # Bottom ruler (x-axis)
        ruler_h = 22
        c.line(0, ruler_h, page_w, ruler_h)
        for x in range(0, int(page_w) + 1, grid_minor):
            tick = 2 if x % grid_major else 4
            c.line(x, 0, x, ruler_h + tick)
            if x % grid_major == 0:
                c.drawString(max(0, x - 6), 4, str(x))

        # Top ruler (x-axis)
        c.line(0, page_h - ruler_h, page_w, page_h - ruler_h)
        for x in range(0, int(page_w) + 1, grid_minor):
            tick = 2 if x % grid_major else 4
            c.line(x, page_h - ruler_h - tick, x, page_h)
            if x % grid_major == 0:
                c.drawString(max(0, x - 6), page_h - ruler_h + 3, str(x))

        # --- Sample values + coordinate labels ---
        c.setFont('Helvetica', 7)
        c.setFillColorRGB(1, 0, 0)
        samples = [
            ('period_from', '01   01   2026'),
            ('period_to', '03   31   2026'),
            ('payee_tin', '000-000-000-000'),
            ('payee_name', 'Sample Payee Name'),
            ('payee_address', 'Sample Payee Address'),
            ('payor_tin', '007-995-068-000'),
            ('payor_name', '888 German Motors, Inc.'),
            ('payor_address', '10 Calle Industria, Brgy. Bagumbayan, Quezon City'),
            ('row_income_type', 'Payment for Supplier'),
            ('row_atc', 'WC 158'),
            ('row_month1_right', '0.00'),
            ('row_month2_right', '7,500.00'),
            ('row_month3_right', '0.00'),
            ('row_total_right', '7,500.00'),
            ('row_tax_withheld_right', '394.74'),
        ]
        for key, sample_text in samples:
            if key not in coords or isinstance(coords[key], (int, float)):
                continue
            x, y = coords[key]
            if 'right' in key:
                c.drawRightString(x, y, sample_text)
            else:
                c.drawString(x, y, sample_text)
            # Crosshair at anchor point
            c.setStrokeColorRGB(1, 0, 0)
            c.setLineWidth(0.5)
            c.line(x - 4, y, x + 4, y)
            c.line(x, y - 4, x, y + 4)
            c.setFillColorRGB(1, 0, 0)
            # Coordinate label: "key (x, y)"
            c.setFillColorRGB(0.2, 0.4, 0.8)
            c.setFont('Helvetica', 6)
            label = '{} ({}, {})'.format(key, int(x), int(y))
            c.drawString(x + 6, y + 2, label)
            c.setFont('Helvetica', 7)
            c.setFillColorRGB(1, 0, 0)

        c.setFillColorRGB(0, 0, 0)
        c.setFont('Helvetica', 7)
        c.drawString(35, 35, 'Grid: 18pt minor, 72pt major. Rulers on all 4 edges show x (horizontal) and y (vertical). Red + = anchor. Blue = key (x,y) for bir_2307_coords.json.')

        c.showPage()
        c.save()
        buf.seek(0)
        return buf
    except Exception as e:
        app.logger.warning('2307 calibration PDF exception: %s', e)
        return None


def _coords_to_json_serializable(coords):
    """Convert coords dict (tuples) to JSON-serializable format [x,y] or scalar."""
    out = {}
    for k, v in coords.items():
        if isinstance(v, tuple) and len(v) >= 2:
            out[k] = [round(v[0], 1), round(v[1], 1)]
        elif isinstance(v, (int, float)):
            out[k] = round(float(v), 1) if isinstance(v, float) else v
        else:
            out[k] = v
    return out


@app.route('/api/forms/2307/coords', methods=['GET'])
@login_required
def get_2307_coords():
    """Return current BIR 2307 coordinates for the alignment tool."""
    coords = _load_bir_2307_coords()
    return jsonify(_coords_to_json_serializable(coords))


@app.route('/api/forms/2307/coords', methods=['PUT'])
@login_required
def save_2307_coords():
    """Save BIR 2307 coordinates from the alignment tool."""
    import json
    data = request.get_json()
    if not data:
        return jsonify({'error': 'JSON body required'}), 400
    coords_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bir_2307_coords.json')
    try:
        # Preserve _comment, only update coord fields
        existing = {}
        if os.path.isfile(coords_path):
            with open(coords_path, 'r', encoding='utf-8') as f:
                existing = json.load(f)
        for k, v in data.items():
            if k.startswith('_'):
                continue
            if isinstance(v, list) and len(v) >= 2:
                existing[k] = [float(v[0]), float(v[1])]
            elif isinstance(v, (int, float)):
                existing[k] = float(v)
        if '_comment' not in existing:
            existing['_comment'] = 'BIR Form 2307 overlay coordinates.'
        with open(coords_path, 'w', encoding='utf-8') as f:
            json.dump(existing, f, indent=2)
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/forms/2307/calibration', methods=['GET'])
@app.route('/api/forms/2307/calibration', methods=['POST'])
@login_required
def serve_2307_calibration_pdf():
    """Serve BIR Form 2307 with calibration overlay. POST with JSON body {coords} to preview custom coords."""
    pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '2307 Jan 2018 ENCS v3.pdf')
    if not os.path.isfile(pdf_path):
        return jsonify({'error': '2307 form PDF not found'}), 404

    coords_override = None
    if request.method == 'POST':
        data = request.get_json()
        if data and 'coords' in data:
            coords_override = data.get('coords')

    overlay_buf = _build_2307_calibration_pdf(coords_override)
    if overlay_buf is None:
        return jsonify({'error': 'Failed to generate calibration overlay'}), 500

    try:
        from io import BytesIO
        from pypdf import PdfReader, PdfWriter

        reader = PdfReader(pdf_path)
        overlay_reader = PdfReader(overlay_buf)
        background_page = reader.pages[0]
        overlay_page = overlay_reader.pages[0]
        background_page.merge_page(overlay_page)

        writer = PdfWriter()
        writer.add_page(background_page)
        buf = BytesIO()
        writer.write(buf)
        buf.seek(0)
        return send_file(buf, mimetype='application/pdf', as_attachment=False, download_name='BIR-2307-calibration.pdf')
    except Exception as e:
        return jsonify({'error': 'Calibration PDF failed', 'detail': str(e)}), 500


@app.route('/api/journal', methods=['POST'])
@login_required
def create_journal_entry():
    """Create a manual journal entry for current company"""
    data = request.json
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        total_debit = sum(posting['amount'] for posting in data['postings'] if posting['type'] == 'debit')
        figures_value = data.get('figures')
        if figures_value is not None and figures_value != '':
            try:
                figures_value = float(figures_value)
            except (TypeError, ValueError):
                figures_value = total_debit
        else:
            figures_value = total_debit
        amount_in_words_value = (data.get('amount_in_words') or '').strip()
        if not amount_in_words_value and figures_value:
            amount_in_words_value = number_to_words(figures_value) + ' pesos'
        reference_value = data.get('reference', '').strip() if data.get('reference') else ''
        
        transaction = Transaction(
            company_id=cid,
            date=datetime.strptime(data['date'], '%Y-%m-%d').date(),
            description=data['description'],
            reference=reference_value,
            transaction_type='Journal',
            document_type=data.get('document_type', 'CV'),
            payable_name=data.get('payable_name', ''),
            check_number=data.get('check_number', ''),
            figures=figures_value,
            amount_in_words=amount_in_words_value,
            created_by='User'
        )
        db_session.add(transaction)
        db_session.flush()
        
        for posting_data in data['postings']:
            sub_val = posting_data.get('subsidiary')
            sub_val = (sub_val or '').strip() if isinstance(sub_val, str) else ''
            posting = Posting(
                transaction_id=transaction.id,
                debit_account_id=posting_data['account_id'] if posting_data['type'] == 'debit' else None,
                credit_account_id=posting_data['account_id'] if posting_data['type'] == 'credit' else None,
                amount=posting_data['amount'],
                subsidiary=sub_val
            )
            db_session.add(posting)
        
        db_session.commit()
        notify_data_changed()
        return jsonify({
            'message': 'Journal entry created successfully', 
            'id': transaction.id,
            'reference': transaction.reference
        })
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


@app.route('/api/journal/<int:entry_id>', methods=['PUT'])
@login_required
def update_journal_entry(entry_id):
    """Update an existing journal entry (current company)"""
    data = request.json
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        transaction = db_session.query(Transaction).filter(
            Transaction.id == entry_id,
            Transaction.transaction_type == 'Journal',
            (Transaction.company_id == cid) | (Transaction.company_id == None)
        ).first()
        if not transaction:
            return jsonify({'error': 'Journal entry not found'}), 404
        
        db_session.query(Posting).filter(Posting.transaction_id == entry_id).delete()
        
        # Use figures from request if provided, otherwise calculate from total debit
        total_debit = sum(posting['amount'] for posting in data['postings'] if posting['type'] == 'debit')
        figures_value = data.get('figures')
        if figures_value is not None and figures_value != '':
            try:
                figures_value = float(figures_value)
            except (TypeError, ValueError):
                figures_value = total_debit
        else:
            figures_value = total_debit
        amount_in_words_value = (data.get('amount_in_words') or '').strip()
        if not amount_in_words_value and figures_value:
            amount_in_words_value = number_to_words(figures_value) + ' pesos'
        
        # Update transaction details
        transaction.date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        transaction.description = data['description']
        transaction.reference = data.get('reference', '')
        transaction.document_type = data.get('document_type', transaction.document_type or 'CV')
        transaction.payable_name = data.get('payable_name', '')
        transaction.check_number = data.get('check_number', '')
        transaction.figures = figures_value
        transaction.amount_in_words = amount_in_words_value
        
        for posting_data in data['postings']:
            sub_val = posting_data.get('subsidiary')
            sub_val = (sub_val or '').strip() if isinstance(sub_val, str) else ''
            posting = Posting(
                transaction_id=transaction.id,
                debit_account_id=posting_data['account_id'] if posting_data['type'] == 'debit' else None,
                credit_account_id=posting_data['account_id'] if posting_data['type'] == 'credit' else None,
                amount=posting_data['amount'],
                subsidiary=sub_val
            )
            db_session.add(posting)
        
        db_session.commit()
        notify_data_changed()
        return jsonify({'message': 'Journal entry updated successfully', 'id': transaction.id})
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


@app.route('/api/journal/<int:entry_id>', methods=['DELETE'])
@login_required
def delete_journal_entry(entry_id):
    """Delete a journal entry (current company)"""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        transaction = db_session.query(Transaction).filter(
            Transaction.id == entry_id,
            Transaction.transaction_type == 'Journal',
            (Transaction.company_id == cid) | (Transaction.company_id == None)
        ).first()
        if not transaction:
            return jsonify({'error': 'Journal entry not found'}), 404
        db_session.delete(transaction)
        db_session.commit()
        notify_data_changed()
        return jsonify({'message': 'Journal entry deleted successfully'}), 200
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


# ==================== SUBSIDIARIES (using customers) ====================

@app.route('/api/subsidiaries', methods=['GET'])
@login_required
def get_subsidiaries():
    """List subsidiaries (customers) for current company - for subsidiary dropdown/list."""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        customers = db_session.query(Customer).filter(
            (Customer.company_id == cid) | (Customer.company_id == None),
            Customer.is_active == True
        ).order_by(Customer.name).all()
        result = [
            {'id': c.id, 'subcode': c.code or '', 'name': c.name}
            for c in customers
        ]
        return jsonify(result)
    finally:
        db_session.close()


@app.route('/api/subsidiaries', methods=['POST'])
@login_required
def create_subsidiary():
    """Create a subsidiary (stored as customer) so it can be used in journal subsidiary field."""
    data = request.json
    subcode = (data.get('subcode') or '').strip()
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'Subsidiary name is required'}), 400
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        if subcode:
            existing = db_session.query(Customer).filter(
                (Customer.company_id == cid) | (Customer.company_id == None),
                Customer.code == subcode
            ).first()
            if existing:
                return jsonify({'error': 'Sub code already exists'}), 400
        customer = Customer(
            company_id=cid,
            code=subcode or None,
            name=name
        )
        db_session.add(customer)
        db_session.commit()
        return jsonify({
            'message': 'Subsidiary added successfully',
            'id': customer.id,
            'subcode': customer.code or '',
            'name': customer.name
        })
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


@app.route('/api/subsidiaries/<int:subsidiary_id>', methods=['PUT'])
@login_required
def update_subsidiary(subsidiary_id):
    """Update a subsidiary (customer)."""
    data = request.json
    subcode = (data.get('subcode') or '').strip()
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'Subsidiary name is required'}), 400
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        customer = db_session.query(Customer).filter(
            Customer.id == subsidiary_id,
            (Customer.company_id == cid) | (Customer.company_id == None)
        ).first()
        if not customer:
            return jsonify({'error': 'Subsidiary not found'}), 404
        if subcode:
            other = db_session.query(Customer).filter(
                (Customer.company_id == cid) | (Customer.company_id == None),
                Customer.code == subcode,
                Customer.id != subsidiary_id
            ).first()
            if other:
                return jsonify({'error': 'Sub code already in use'}), 400
        customer.code = subcode or None
        customer.name = name
        db_session.commit()
        return jsonify({'message': 'Subsidiary updated successfully'})
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


@app.route('/api/subsidiaries/<int:subsidiary_id>', methods=['DELETE'])
@login_required
def delete_subsidiary(subsidiary_id):
    """Delete (deactivate) a subsidiary (customer)."""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        customer = db_session.query(Customer).filter(
            Customer.id == subsidiary_id,
            (Customer.company_id == cid) | (Customer.company_id == None)
        ).first()
        if not customer:
            return jsonify({'error': 'Subsidiary not found'}), 404
        customer.is_active = False
        db_session.commit()
        return jsonify({'message': 'Subsidiary deleted successfully'})
    except Exception as e:
        db_session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        db_session.close()


# ==================== REPORTS ====================

@app.route('/api/dashboard')
@login_required
def dashboard():
    """Get dashboard data for current company"""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        acc_filter = (Account.company_id == cid) | (Account.company_id == None)
        asset_count = db_session.query(Account).filter(Account.type == 'Asset').filter(acc_filter).count()
        liability_count = db_session.query(Account).filter(Account.type == 'Liability').filter(acc_filter).count()
        equity_count = db_session.query(Account).filter(Account.type == 'Equity').filter(acc_filter).count()
        income_count = db_session.query(Account).filter(Account.type == 'Income').filter(acc_filter).count()
        expense_count = db_session.query(Account).filter(Account.type == 'Expense').filter(acc_filter).count()
        
        txn_filter = (Transaction.company_id == cid) | (Transaction.company_id == None)
        asset_debits = db_session.query(func.sum(Posting.amount)).join(
            Account, Posting.debit_account_id == Account.id
        ).filter(Account.type == 'Asset').filter(acc_filter).scalar() or 0
        asset_credits = db_session.query(func.sum(Posting.amount)).join(
            Account, Posting.credit_account_id == Account.id
        ).filter(Account.type == 'Asset').filter(acc_filter).scalar() or 0
        liability_debits = db_session.query(func.sum(Posting.amount)).join(
            Account, Posting.debit_account_id == Account.id
        ).filter(Account.type == 'Liability').filter(acc_filter).scalar() or 0
        liability_credits = db_session.query(func.sum(Posting.amount)).join(
            Account, Posting.credit_account_id == Account.id
        ).filter(Account.type == 'Liability').filter(acc_filter).scalar() or 0
        income_debits = db_session.query(func.sum(Posting.amount)).join(
            Account, Posting.debit_account_id == Account.id
        ).filter(Account.type == 'Income').filter(acc_filter).scalar() or 0
        income_credits = db_session.query(func.sum(Posting.amount)).join(
            Account, Posting.credit_account_id == Account.id
        ).filter(Account.type == 'Income').filter(acc_filter).scalar() or 0
        expense_debits = db_session.query(func.sum(Posting.amount)).join(
            Account, Posting.debit_account_id == Account.id
        ).filter(Account.type == 'Expense').filter(acc_filter).scalar() or 0
        expense_credits = db_session.query(func.sum(Posting.amount)).join(
            Account, Posting.credit_account_id == Account.id
        ).filter(Account.type == 'Expense').filter(acc_filter).scalar() or 0
        
        total_assets = asset_debits - asset_credits
        total_liabilities = liability_credits - liability_debits
        total_income = income_credits - income_debits
        total_expenses = expense_debits - expense_credits
        
        cash_account = db_session.query(Account).filter(Account.type == 'Asset').filter(acc_filter).first()
        cash_balance = 0
        if cash_account:
            cash_debits = db_session.query(func.sum(Posting.amount)).filter(
                Posting.debit_account_id == cash_account.id
            ).scalar() or 0
            cash_credits = db_session.query(func.sum(Posting.amount)).filter(
                Posting.credit_account_id == cash_account.id
            ).scalar() or 0
            cash_balance = cash_debits - cash_credits
        
        net_income = total_income - total_expenses
        recent_transactions = db_session.query(Transaction).filter(txn_filter).order_by(Transaction.date.desc()).limit(5).all()
        
        return jsonify({
            'accounts': {
                'assets': asset_count,
                'liabilities': liability_count,
                'equity': equity_count,
                'income': income_count,
                'expenses': expense_count
            },
            'balances': {
                'total_assets': float(total_assets),
                'total_liabilities': float(total_liabilities),
                'total_income': float(total_income),
                'total_expenses': float(total_expenses),
                'cash_balance': float(cash_balance),
                'net_income': float(net_income),
                'net_worth': float(total_assets - total_liabilities)
            },
            'recent_transactions': [{
                'id': t.id,
                'date': t.date.isoformat(),
                'description': t.description,
                'amount': float(t.figures) if t.figures else 0.0
            } for t in recent_transactions]
        })
    finally:
        db_session.close()


@app.route('/api/transactions')
@login_required
def get_transactions():
    """Get all transactions for current company (eager load postings and accounts to avoid N+1)."""
    cid = get_current_company_id()
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    db_session = get_session(engine)
    try:
        q = db_session.query(Transaction).filter(
            (Transaction.company_id == cid) | (Transaction.company_id == None)
        )
        if date_from:
            try:
                df = datetime.strptime(date_from, '%Y-%m-%d').date()
                q = q.filter(Transaction.date >= df)
            except ValueError:
                pass
        if date_to:
            try:
                dt = datetime.strptime(date_to, '%Y-%m-%d').date()
                q = q.filter(Transaction.date <= dt)
            except ValueError:
                pass
        transactions = q.options(
            joinedload(Transaction.postings).joinedload(Posting.debit_account),
            joinedload(Transaction.postings).joinedload(Posting.credit_account),
        ).order_by(Transaction.date.desc()).all()
        
        result = []
        for txn in transactions:
            payee_code = ''
            payee_name = (getattr(txn, 'payable_name', None) or '').strip()
            if payee_name:
                cust = db_session.query(Customer).filter(
                    (Customer.company_id == cid) | (Customer.company_id == None),
                    Customer.name.ilike(f'%{payee_name}%')
                ).first()
                if not cust and len(payee_name) >= 2:
                    cust = db_session.query(Customer).filter(
                        (Customer.company_id == cid) | (Customer.company_id == None),
                        Customer.name.ilike(f'{payee_name}%')
                    ).first()
                if cust and cust.code:
                    payee_code = (cust.code or '').strip()
            postings = []
            for posting in txn.postings:
                if posting.debit_account_id:
                    postings.append({
                        'account_id': posting.debit_account_id,
                        'account_code': posting.debit_account.account_code,
                        'account_name': posting.debit_account.name,
                        'subsidiary': posting.subsidiary,
                        'debit_amount': float(posting.amount),
                        'credit_amount': 0
                    })
                if posting.credit_account_id:
                    postings.append({
                        'account_id': posting.credit_account_id,
                        'account_code': posting.credit_account.account_code,
                        'account_name': posting.credit_account.name,
                        'subsidiary': posting.subsidiary,
                        'debit_amount': 0,
                        'credit_amount': float(posting.amount)
                    })
            
            result.append({
                'id': txn.id,
                'date': txn.date.isoformat(),
                'description': txn.description,
                'reference': txn.reference,
                'transaction_type': txn.transaction_type or 'Journal',
                'payable_name': getattr(txn, 'payable_name', None) or '',
                'payee_code': payee_code,
                'postings': postings
            })
        
        return jsonify(result)
    finally:
        db_session.close()


@app.route('/api/reports/trial-balance')
@login_required
def trial_balance():
    """Generate trial balance report for current company (bulk aggregation, no N+1)."""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        debit_totals, credit_totals = _posting_totals_by_account(db_session)
        accounts = db_session.query(Account).filter(
            (Account.company_id == cid) | (Account.company_id == None)
        ).order_by(Account.account_code).all()
        result = []
        total_debits = 0.0
        total_credits = 0.0
        for account in accounts:
            balance = float(debit_totals.get(account.id, 0)) - float(credit_totals.get(account.id, 0))
            if balance > 0:
                debit, credit = balance, 0
            elif balance < 0:
                debit, credit = 0, abs(balance)
            else:
                debit, credit = 0, 0
            if debit != 0 or credit != 0:
                result.append({
                    'account_code': account.account_code or '',
                    'account_name': account.name,
                    'debit': debit,
                    'credit': credit
                })
                total_debits += debit
                total_credits += credit
        return jsonify({
            'accounts': result,
            'total_debits': total_debits,
            'total_credits': total_credits,
            'balanced': abs(total_debits - total_credits) < 0.01
        })
    finally:
        db_session.close()


@app.route('/api/reports/unbalanced-entries')
@login_required
def unbalanced_entries():
    """List journal entries (CV/JV/OR/PO/SI) where total debits != total credits within that transaction."""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        transactions = db_session.query(Transaction).filter(
            Transaction.transaction_type == 'Journal',
            (Transaction.company_id == cid) | (Transaction.company_id == None)
        ).options(joinedload(Transaction.postings)).order_by(Transaction.date.desc()).all()
        result = []
        for txn in transactions:
            sum_debit = sum(float(p.amount) for p in txn.postings if p.debit_account_id)
            sum_credit = sum(float(p.amount) for p in txn.postings if p.credit_account_id)
            variance = abs(sum_debit - sum_credit)
            if variance >= 0.01:
                result.append({
                    'id': txn.id,
                    'reference': txn.reference or '',
                    'document_type': txn.document_type or 'JV',
                    'date': txn.date.isoformat() if txn.date else '',
                    'variance': round(variance, 2),
                    'description': (txn.description or '')[:80]
                })
        return jsonify(result)
    finally:
        db_session.close()


@app.route('/api/reports/account-ledger/<int:account_id>')
@login_required
def account_ledger(account_id):
    """Generate account ledger report for current company"""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        account = db_session.query(Account).filter(
            Account.id == account_id,
            (Account.company_id == cid) | (Account.company_id == None)
        ).first()
        if not account:
            return jsonify({'error': 'Account not found'}), 404
        
        postings = db_session.query(Posting).join(Transaction).options(
            joinedload(Posting.transaction)
        ).filter(
            or_(Posting.debit_account_id == account_id, Posting.credit_account_id == account_id)
        ).order_by(Transaction.date, Posting.id).all()
        
        entries = []
        running_balance = 0.0
        
        for posting in postings:
            reference = posting.transaction.reference or f"CV-{str(posting.transaction.id).zfill(3)}"
            
            if posting.debit_account_id == account_id:
                running_balance += float(posting.amount)
                entry_type = 'Debit'
                amount = float(posting.amount)
            else:
                running_balance -= float(posting.amount)
                entry_type = 'Credit'
                amount = -float(posting.amount)
            
            entries.append({
                'date': posting.transaction.date.isoformat(),
                'reference': reference,
                'subsidiary': posting.subsidiary or '',
                'description': posting.transaction.description,
                'type': entry_type,
                'amount': amount,
                'balance': running_balance
            })
        
        debit_sum = db_session.query(func.sum(Posting.amount)).filter(
            Posting.debit_account_id == account_id
        ).scalar() or 0
        credit_sum = db_session.query(func.sum(Posting.amount)).filter(
            Posting.credit_account_id == account_id
        ).scalar() or 0
        current_balance = float(debit_sum) - float(credit_sum)
        return jsonify({
            'account_code': account.account_code or '',
            'account_name': account.name,
            'entries': entries,
            'current_balance': current_balance
        })
    finally:
        db_session.close()


def _posting_totals_by_account(db_session):
    """Return (debit_totals, credit_totals) as dicts account_id -> sum. One query each instead of per-account."""
    debit_rows = db_session.query(Posting.debit_account_id, func.sum(Posting.amount)).filter(
        Posting.debit_account_id.isnot(None)
    ).group_by(Posting.debit_account_id).all()
    credit_rows = db_session.query(Posting.credit_account_id, func.sum(Posting.amount)).filter(
        Posting.credit_account_id.isnot(None)
    ).group_by(Posting.credit_account_id).all()
    debit_totals = {int(aid): float(amt) for aid, amt in debit_rows if amt}
    credit_totals = {int(aid): float(amt) for aid, amt in credit_rows if amt}
    return debit_totals, credit_totals


@app.route('/api/reports/income-statement')
@login_required
def income_statement():
    """Generate income statement for current company (bulk aggregation, no N+1)."""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        acc_filter = (Account.company_id == cid) | (Account.company_id == None)
        debit_totals, credit_totals = _posting_totals_by_account(db_session)
        income_accounts = db_session.query(Account).filter(Account.type == 'Income').filter(acc_filter).all()
        income_list = []
        total_income = 0.0
        for account in income_accounts:
            balance = float(credit_totals.get(account.id, 0)) - float(debit_totals.get(account.id, 0))
            if balance != 0:
                income_list.append({'name': account.name, 'amount': balance})
                total_income += balance
        expense_accounts = db_session.query(Account).filter(Account.type == 'Expense').filter(acc_filter).all()
        expense_list = []
        total_expenses = 0.0
        for account in expense_accounts:
            balance = float(debit_totals.get(account.id, 0)) - float(credit_totals.get(account.id, 0))
            if balance != 0:
                expense_list.append({'name': account.name, 'amount': balance})
                total_expenses += balance
        net_income = total_income - total_expenses
        return jsonify({
            'income': income_list,
            'expenses': expense_list,
            'total_income': total_income,
            'total_expenses': total_expenses,
            'net_income': net_income
        })
    finally:
        db_session.close()


@app.route('/api/reports/balance-sheet')
@login_required
def balance_sheet():
    """Generate balance sheet for current company (bulk aggregation, no N+1)."""
    cid = get_current_company_id()
    db_session = get_session(engine)
    try:
        acc_filter = (Account.company_id == cid) | (Account.company_id == None)
        debit_totals, credit_totals = _posting_totals_by_account(db_session)
        asset_accounts = db_session.query(Account).filter(Account.type == 'Asset').filter(acc_filter).all()
        asset_list = []
        total_assets = 0.0
        for account in asset_accounts:
            balance = float(debit_totals.get(account.id, 0)) - float(credit_totals.get(account.id, 0))
            if balance != 0:
                asset_list.append({'name': account.name, 'amount': balance})
                total_assets += balance
        liability_accounts = db_session.query(Account).filter(Account.type == 'Liability').filter(acc_filter).all()
        liability_list = []
        total_liabilities = 0.0
        for account in liability_accounts:
            balance = float(credit_totals.get(account.id, 0)) - float(debit_totals.get(account.id, 0))
            if balance != 0:
                liability_list.append({'name': account.name, 'amount': balance})
                total_liabilities += balance
        equity_accounts = db_session.query(Account).filter(Account.type == 'Equity').filter(acc_filter).all()
        equity_list = []
        total_equity = 0.0
        for account in equity_accounts:
            balance = float(credit_totals.get(account.id, 0)) - float(debit_totals.get(account.id, 0))
            if balance != 0:
                equity_list.append({'name': account.name, 'amount': balance})
                total_equity += balance
        income_debits = db_session.query(func.sum(Posting.amount)).join(
            Account, Posting.debit_account_id == Account.id
        ).filter(Account.type == 'Income').filter(acc_filter).scalar() or 0
        income_credits = db_session.query(func.sum(Posting.amount)).join(
            Account, Posting.credit_account_id == Account.id
        ).filter(Account.type == 'Income').filter(acc_filter).scalar() or 0
        expense_debits = db_session.query(func.sum(Posting.amount)).join(
            Account, Posting.debit_account_id == Account.id
        ).filter(Account.type == 'Expense').filter(acc_filter).scalar() or 0
        expense_credits = db_session.query(func.sum(Posting.amount)).join(
            Account, Posting.credit_account_id == Account.id
        ).filter(Account.type == 'Expense').filter(acc_filter).scalar() or 0
        
        net_income = (float(income_credits) - float(income_debits)) - (float(expense_debits) - float(expense_credits))
        
        # Add net income to equity (retained earnings)
        if net_income != 0:
            total_equity += net_income
        
        # Check if balanced
        balanced = abs(total_assets - (total_liabilities + total_equity)) < 0.01
        
        return jsonify({
            'assets': asset_list,
            'liabilities': liability_list,
            'equity': equity_list,
            'total_assets': total_assets,
            'total_liabilities': total_liabilities,
            'total_equity': total_equity,
            'net_income': net_income,
            'balanced': balanced
        })
    finally:
        db_session.close()


# ==================== EXCEL IMPORT (per company) ====================

@app.route('/api/import/template', methods=['GET'])
@login_required
def download_import_template():
    """Download Excel template for import (Chart of Accounts, Payors/Payees, etc.)"""
    try:
        template_path = os.path.join(app.config['UPLOAD_FOLDER'], 'import_template.xlsx')
        if os.path.isfile(template_path):
            return send_file(
                template_path,
                as_attachment=True,
                download_name='accounting_import_template.xlsx',
                mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
        # Generate template if file doesn't exist
        wb = openpyxl.Workbook()
        ws_accounts = wb.active
        ws_accounts.title = "CHART OF ACCOUNTS"
        ws_accounts.append(['ACCOUNT CODE', 'ACCOUNT TITLE', 'ACCOUNT CLASSIFICATION', 'Type'])
        ws_accounts.append(['10001', 'Petty Cash Fund', 'Current Asset', 'Asset'])
        ws_accounts.append(['10101', 'Accounts Receivable', 'Current Asset', 'Asset'])
        ws_accounts.append(['20001', 'Accounts Payable', 'Current Liabilities', 'Liability'])
        ws_customers = wb.create_sheet("Customers")
        ws_customers.append(['Code', 'Name', 'Email', 'Phone', 'Address', 'Credit Limit'])
        ws_customers.append(['', 'Sample Customer', 'customer@example.com', '', '', 0])
        wb.save(template_path)
        return send_file(
            template_path,
            as_attachment=True,
            download_name='accounting_import_template.xlsx',
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/import/excel', methods=['POST'])
@login_required
def import_excel():
    """Import data from Excel into the current company only."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    if not (file.filename.endswith('.xlsx') or file.filename.endswith('.xlsm')):
        return jsonify({'error': 'Only Excel files (.xlsx, .xlsm) are supported'}), 400

    cid = get_current_company_id()
    try:
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        wb = openpyxl.load_workbook(filepath, data_only=True)
        db_session = get_session(engine)
        imported = {'accounts': 0, 'customers': 0, 'suppliers': 0, 'transactions': 0}
        try:
            # Import Accounts (current company only)
            for sheet_name in ['Accounts', 'Chart of Accounts', 'accounts', 'CHART OF ACCOUNTS']:
                if sheet_name in wb.sheetnames:
                    df = pd.read_excel(filepath, sheet_name=sheet_name)
                    for _, row in df.iterrows():
                        try:
                            account_code = str(row.get('ACCOUNT COL', row.get('ACCOUNT CODE', row.get('Code', row.get('Account Code', ''))))).strip()
                            account_title = str(row.get('ACCOUNT TITLE', row.get('Account Title', row.get('Name', row.get('Account Name', ''))))).strip()
                            account_class = str(row.get('ACCOUNT CLASSIFICATION', row.get('Account Classification', row.get('Type', row.get('Account Type', ''))))).strip()
                            if not account_code and not account_title:
                                continue
                            if not account_code:
                                account_code = account_title[:20] if account_title else ''
                            type_map = {
                                'Current Asset': 'Asset', 'Noncurrent Asset': 'Asset', 'Asset': 'Asset',
                                'Current Liabilities': 'Liability', 'Noncurrent Liabilities': 'Liability', 'Liability': 'Liability',
                                'Equity': 'Equity', 'Income': 'Income', 'Revenue': 'Income', 'Expense': 'Expense',
                                'Cost of Sales': 'Expense', 'Operating Expense': 'Expense'
                            }
                            account_type = type_map.get(account_class, 'Asset')
                            balance = float(row.get('Balance', row.get('BALANCE', 0))) if pd.notna(row.get('Balance', row.get('BALANCE', 0))) else 0.0
                            existing = db_session.query(Account).filter(
                                (Account.company_id == cid) | (Account.company_id == None),
                                Account.account_code == account_code
                            ).first()
                            if not existing:
                                acc = Account(company_id=cid, account_code=account_code, name=account_title or account_code, type=account_type, balance=balance)
                                db_session.add(acc)
                                imported['accounts'] += 1
                        except Exception:
                            continue
                    break

            # Import Customers (current company only)
            for sheet_name in ['Customers', 'customers', 'Payors', 'Payor/PAYEE']:
                if sheet_name in wb.sheetnames:
                    df = pd.read_excel(filepath, sheet_name=sheet_name)
                    for _, row in df.iterrows():
                        try:
                            name = str(row.get('Name', row.get('Customer Name', row.get('NAME', '')))).strip()
                            if not name:
                                continue
                            code = str(row.get('Code', row.get('CODE', ''))).strip() if pd.notna(row.get('Code', row.get('CODE'))) else None
                            email = str(row.get('Email', '')) if pd.notna(row.get('Email')) else None
                            phone = str(row.get('Phone', '')) if pd.notna(row.get('Phone')) else None
                            address = str(row.get('Address', '')) if pd.notna(row.get('Address')) else None
                            credit_limit = float(row.get('Credit Limit', 0)) if pd.notna(row.get('Credit Limit', 0)) else 0.0
                            if code:
                                # Only skip if code already exists in this company (same code allowed in different companies)
                                existing = db_session.query(Customer).filter(
                                    Customer.company_id == cid,
                                    Customer.code == code
                                ).first()
                                if existing:
                                    continue
                            cust = Customer(company_id=cid, code=code or None, name=name, email=email, phone=phone, address=address, credit_limit=credit_limit)
                            db_session.add(cust)
                            imported['customers'] += 1
                        except Exception:
                            continue
                    break

            db_session.commit()
            notify_data_changed()
        except Exception as e:
            db_session.rollback()
            if os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({'error': str(e)}), 400
        finally:
            db_session.close()
        if os.path.exists(filepath):
            os.remove(filepath)
        return jsonify({'message': 'Import completed successfully', 'imported': imported}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 400


if __name__ == '__main__':
    print("Starting DELODUR CORPORATION Accounting System...")
    print("Make sure MySQL is running and database 'delodur_accounting' exists!")
    app.run(host='0.0.0.0', port=5001, debug=True)
