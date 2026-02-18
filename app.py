"""
Full Accounting System - Flask Backend
"""
from flask import Flask, render_template, request, jsonify
from datetime import datetime, date, timedelta
import pandas as pd
import openpyxl
from werkzeug.utils import secure_filename
import os
from models import (
    init_db, get_session, Account, Transaction, Posting,
    Customer, Supplier, Invoice, InvoicePayment, Bill, BillPayment, Period, AuditLog,
    Subsidiary, account_subsidiary_links, subsidiary_customer_links, subsidiary_supplier_links
)
from sqlalchemy import func, or_, and_, select, insert, delete
from sqlalchemy.orm import joinedload

app = Flask(__name__)
app.config['JSON_SORT_KEYS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create uploads directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize database
engine = init_db()


# ==================== ERROR HANDLERS ====================

@app.errorhandler(500)
def handle_500_error(e):
    """Ensure API errors return JSON"""
    import traceback
    traceback.print_exc()
    return jsonify({'error': 'Internal server error: ' + str(e)}), 500

@app.errorhandler(Exception)
def handle_exception(e):
    """Handle all unhandled exceptions"""
    import traceback
    traceback.print_exc()
    return jsonify({'error': 'An error occurred: ' + str(e)}), 500


# ==================== HELPER FUNCTIONS ====================

# Account types that have "debit" natural balance (debit increases, credit decreases)
DEBIT_NATURAL_TYPES = ('Asset', 'Expense')

def apply_posting_to_balance(session, account_id, amount, is_debit, reverse=False):
    """Update account balance for one posting. reverse=True undoes the posting."""
    account = session.query(Account).get(account_id)
    if not account:
        return
    delta = amount if not reverse else -amount
    if account.type in DEBIT_NATURAL_TYPES:
        # Debit increases, credit decreases
        account.balance += delta if is_debit else -delta
    else:
        # Liability, Equity, Income: credit increases, debit decreases
        account.balance += -delta if is_debit else delta


def create_transaction(session, date_val, description, reference, transaction_type, postings_data, created_by='System'):
    """Helper to create a transaction with postings"""
    # Validate double-entry
    total_debits = sum(p['amount'] for p in postings_data if p.get('type') == 'debit')
    total_credits = sum(p['amount'] for p in postings_data if p.get('type') == 'credit')
    
    if abs(total_debits - total_credits) > 0.01:
        raise ValueError(f'Transaction must balance. Debits: {total_debits}, Credits: {total_credits}')
    
    transaction = Transaction(
        date=date_val,
        description=description,
        reference=reference or '',
        transaction_type=transaction_type,
        created_by=created_by
    )
    session.add(transaction)
    session.flush()
    
    # Create postings and update account balances (correct debit/credit by account type)
    for posting_data in postings_data:
        is_debit = posting_data.get('type') == 'debit'
        amount = posting_data['amount']
        account_id = posting_data['account_id']
        posting = Posting(
            transaction_id=transaction.id,
            amount=amount,
            subsidiary=posting_data.get('subsidiary', '')
        )
        if is_debit:
            posting.debit_account_id = account_id
        else:
            posting.credit_account_id = account_id
        session.add(posting)
        apply_posting_to_balance(session, account_id, amount, is_debit, reverse=False)
    
    return transaction


def log_audit(session, user, action, table_name, record_id, old_value=None, new_value=None, ip_address=None):
    """Log audit trail"""
    log = AuditLog(
        user=user,
        action=action,
        table_name=table_name,
        record_id=record_id,
        old_value=str(old_value) if old_value else None,
        new_value=str(new_value) if new_value else None,
        ip_address=ip_address or request.remote_addr
    )
    session.add(log)


def recompute_all_account_balances(session):
    """
    Recompute every account balance from postings (correct debit/credit by account type).
    Use after fixing balance logic or to repair existing data.
    Returns dict with updated_count and total_accounts.
    """
    accounts = session.query(Account).filter(Account.is_active == True).all()
    account_ids = {a.id: a for a in accounts}
    debit_sums = {}
    credit_sums = {}
    for p in session.query(Posting).all():
        if p.debit_account_id:
            debit_sums[p.debit_account_id] = debit_sums.get(p.debit_account_id, 0.0) + p.amount
        if p.credit_account_id:
            credit_sums[p.credit_account_id] = credit_sums.get(p.credit_account_id, 0.0) + p.amount
    updated = 0
    for acc in accounts:
        debits = debit_sums.get(acc.id, 0.0)
        credits = credit_sums.get(acc.id, 0.0)
        if acc.type in DEBIT_NATURAL_TYPES:
            new_balance = debits - credits
        else:
            new_balance = credits - debits
        if abs(getattr(acc, 'balance', 0) - new_balance) > 0.001:
            acc.balance = new_balance
            updated += 1
        else:
            acc.balance = new_balance
    return {'updated_count': updated, 'total_accounts': len(accounts)}


def _parse_date(s):
    """Parse YYYY-MM-DD string to date or None."""
    if not s:
        return None
    try:
        return datetime.strptime(s, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return None


def get_balance_from_postings(session, account_id, account_type, start_date=None, end_date=None, on_or_before_date=None):
    """
    Compute account balance from postings with optional date filter.
    start_date/end_date: for P&L (inclusive range).
    on_or_before_date: for BS/Trial Balance (txn.date <= this date).
    """
    q = session.query(Posting).join(Transaction).filter(
        or_(Posting.debit_account_id == account_id, Posting.credit_account_id == account_id)
    )
    if start_date is not None:
        q = q.filter(Transaction.date >= start_date)
    if end_date is not None:
        q = q.filter(Transaction.date <= end_date)
    if on_or_before_date is not None:
        q = q.filter(Transaction.date <= on_or_before_date)
    postings = q.all()
    debits = sum(p.amount for p in postings if p.debit_account_id == account_id)
    credits = sum(p.amount for p in postings if p.credit_account_id == account_id)
    if account_type in DEBIT_NATURAL_TYPES:
        return debits - credits
    return credits - debits


# ==================== ROUTES ====================

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')


# ==================== ACCOUNTS ====================

@app.route('/api/accounts', methods=['GET'])
def get_accounts():
    """Get all accounts"""
    session = get_session(engine)
    try:
        accounts = session.query(Account).filter(Account.is_active == True).order_by(Account.account_code, Account.name).all()
        return jsonify([{
            'id': acc.id,
            'account_code': acc.account_code,
            'name': acc.name,
            'type': acc.type,
            'balance': acc.balance,
            'parent_id': acc.parent_id
        } for acc in accounts])
    finally:
        session.close()


@app.route('/api/accounts', methods=['POST'])
def create_account():
    """Create a new account"""
    data = request.json
    session = get_session(engine)
    try:
        account = Account(
            account_code=data.get('account_code'),
            name=data['name'],
            type=data['type'],
            parent_id=data.get('parent_id'),
            balance=0.0
        )
        session.add(account)
        session.commit()
        log_audit(session, 'System', 'Create', 'accounts', account.id, None, account.name)
        session.commit()
        return jsonify({
            'id': account.id,
            'account_code': account.account_code,
            'name': account.name,
            'type': account.type,
            'balance': 0.0
        }), 201
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/accounts/<int:account_id>', methods=['DELETE'])
def delete_account(account_id):
    """Delete an account"""
    session = get_session(engine)
    try:
        account = session.query(Account).get(account_id)
        if not account:
            return jsonify({'error': 'Account not found'}), 404
        
        has_postings = session.query(Posting).filter(
            (Posting.debit_account_id == account_id) | 
            (Posting.credit_account_id == account_id)
        ).first()
        
        if has_postings:
            return jsonify({'error': 'Cannot delete account with transactions'}), 400
        
        account.is_active = False
        session.commit()
        log_audit(session, 'System', 'Delete', 'accounts', account_id, account.name, None)
        session.commit()
        return jsonify({'message': 'Account deleted'}), 200
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/accounts/delete-all', methods=['DELETE'])
def delete_all_accounts():
    """Delete all accounts (use with caution!)"""
    session = get_session(engine)
    try:
        # Check if any accounts have transactions
        accounts_with_transactions = session.query(Account).join(Posting, or_(
            Posting.debit_account_id == Account.id,
            Posting.credit_account_id == Account.id
        )).distinct().count()
        
        if accounts_with_transactions > 0:
            return jsonify({'error': 'Cannot delete accounts that have transactions. Delete transactions first.'}), 400
        
        # Delete all accounts
        count = session.query(Account).count()
        session.query(Account).delete()
        session.commit()
        
        log_audit(session, 'System', 'Delete All', 'accounts', 0, f'{count} accounts', None)
        session.commit()
        
        return jsonify({'message': f'Deleted {count} accounts'}), 200
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


# ==================== CUSTOMERS ====================

@app.route('/api/customers', methods=['GET'])
def get_customers():
    """Get all customers"""
    session = get_session(engine)
    try:
        customers = session.query(Customer).order_by(Customer.name).all()
        return jsonify([{
            'id': c.id,
            'code': getattr(c, 'code', None),
            'name': c.name,
            'tin': getattr(c, 'tin', None),
            'email': c.email,
            'phone': c.phone,
            'address': c.address,
            'credit_limit': c.credit_limit,
            'balance': c.balance
        } for c in customers])
    finally:
        session.close()


@app.route('/api/customers', methods=['POST'])
def create_customer():
    """Create a new customer"""
    data = request.json
    session = get_session(engine)
    try:
        customer = Customer(
            code=data.get('code'),
            name=data['name'],
            tin=data.get('tin'),
            email=data.get('email'),
            phone=data.get('phone'),
            address=data.get('address'),
            credit_limit=data.get('credit_limit', 0.0)
        )
        session.add(customer)
        session.commit()
        log_audit(session, 'System', 'Create', 'customers', customer.id, None, customer.name)
        session.commit()
        return jsonify({
            'id': customer.id,
            'code': getattr(customer, 'code', None),
            'name': customer.name,
            'tin': getattr(customer, 'tin', None),
            'email': customer.email,
            'phone': customer.phone,
            'address': customer.address,
            'credit_limit': customer.credit_limit,
            'balance': 0.0
        }), 201
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/customers/<int:customer_id>', methods=['PUT'])
def update_customer(customer_id):
    """Update a customer"""
    data = request.json
    session = get_session(engine)
    try:
        customer = session.query(Customer).get(customer_id)
        if not customer:
            return jsonify({'error': 'Customer not found'}), 404
        
        old_name = customer.name
        if 'code' in data:
            setattr(customer, 'code', data.get('code'))
        customer.name = data.get('name', customer.name)
        if 'tin' in data:
            setattr(customer, 'tin', data.get('tin'))
        customer.email = data.get('email', customer.email)
        customer.phone = data.get('phone', customer.phone)
        customer.address = data.get('address', customer.address)
        customer.credit_limit = data.get('credit_limit', customer.credit_limit)
        session.commit()
        log_audit(session, 'System', 'Update', 'customers', customer_id, old_name, customer.name)
        session.commit()
        return jsonify({'message': 'Customer updated'}), 200
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/customers/<int:customer_id>', methods=['DELETE'])
def delete_customer(customer_id):
    """Delete a customer"""
    session = get_session(engine)
    try:
        customer = session.query(Customer).get(customer_id)
        if not customer:
            return jsonify({'error': 'Customer not found'}), 404
        
        # Delete all related invoices and their payments
        invoices = session.query(Invoice).filter(Invoice.customer_id == customer_id).all()
        for invoice in invoices:
            # Delete all payments for this invoice
            session.query(InvoicePayment).filter(InvoicePayment.invoice_id == invoice.id).delete(synchronize_session=False)
            # Delete the invoice
            session.delete(invoice)
        
        # Now delete the customer
        session.delete(customer)
        session.commit()
        return jsonify({'message': 'Customer deleted'}), 200
    except Exception as e:
        session.rollback()
        import traceback
        error_msg = f"{type(e).__name__}: {str(e)}"
        traceback.print_exc()
        return jsonify({'error': error_msg}), 400
    finally:
        session.close()


# ==================== INVOICES (AR) ====================

@app.route('/api/invoices', methods=['GET'])
def get_invoices():
    """Get all invoices"""
    session = get_session(engine)
    try:
        invoices = session.query(Invoice).options(joinedload(Invoice.customer)).order_by(Invoice.date.desc()).all()
        result = []
        for inv in invoices:
            paid_amount = sum(p.amount for p in inv.payments)
            result.append({
                'id': inv.id,
                'invoice_number': inv.invoice_number,
                'customer_id': inv.customer_id,
                'customer_name': inv.customer.name,
                'date': inv.date.isoformat(),
                'due_date': inv.due_date.isoformat(),
                'amount': inv.amount,
                'tax': inv.tax,
                'total': inv.total,
                'paid_amount': paid_amount,
                'balance': inv.total - paid_amount,
                'status': inv.status
            })
        return jsonify(result)
    finally:
        session.close()


@app.route('/api/invoices', methods=['POST'])
def create_invoice():
    """Create a new invoice"""
    data = request.json
    session = get_session(engine)
    try:
        # Generate invoice number
        last_inv = session.query(Invoice).order_by(Invoice.id.desc()).first()
        inv_num = f"INV-{datetime.now().year}-{str((last_inv.id if last_inv else 0) + 1).zfill(5)}"
        
        invoice_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        due_date = datetime.strptime(data['due_date'], '%Y-%m-%d').date()
        total = data['amount'] + data.get('tax', 0.0)
        
        invoice = Invoice(
            invoice_number=inv_num,
            customer_id=data['customer_id'],
            date=invoice_date,
            due_date=due_date,
            amount=data['amount'],
            tax=data.get('tax', 0.0),
            total=total,
            description=data.get('description'),
            status='Sent'
        )
        session.add(invoice)
        session.flush()
        
        # Get AR account
        ar_account = session.query(Account).filter(Account.name == 'Accounts Receivable').first()
        sales_account = session.query(Account).filter(Account.name == 'Sales Revenue').first()
        
        if not ar_account or not sales_account:
            return jsonify({'error': 'Required accounts not found. Please set up chart of accounts.'}), 400
        
        # Create transaction
        postings = [
            {'account_id': ar_account.id, 'type': 'debit', 'amount': total},
            {'account_id': sales_account.id, 'type': 'credit', 'amount': data['amount']}
        ]
        if data.get('tax', 0) > 0:
            tax_account = session.query(Account).filter(Account.name == 'Tax Payable').first()
            if tax_account:
                postings.append({'account_id': tax_account.id, 'type': 'credit', 'amount': data['tax']})
        
        transaction = create_transaction(
            session, invoice_date, f"Invoice {inv_num} - {data.get('description', '')}",
            inv_num, 'AR', postings
        )
        invoice.transaction_id = transaction.id
        
        # Update customer balance
        customer = session.query(Customer).get(data['customer_id'])
        if customer:
            customer.balance += total
        
        session.commit()
        log_audit(session, 'System', 'Create', 'invoices', invoice.id, None, inv_num)
        session.commit()
        
        return jsonify({
            'id': invoice.id,
            'invoice_number': invoice.invoice_number,
            'total': invoice.total
        }), 201
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/invoices/<int:invoice_id>/payments', methods=['POST'])
def record_invoice_payment(invoice_id):
    """Record payment for an invoice"""
    data = request.json
    session = get_session(engine)
    try:
        invoice = session.query(Invoice).get(invoice_id)
        if not invoice:
            return jsonify({'error': 'Invoice not found'}), 404
        
        paid_amount = sum(p.amount for p in invoice.payments)
        if paid_amount + data['amount'] > invoice.total:
            return jsonify({'error': 'Payment amount exceeds invoice total'}), 400
        
        payment_date = datetime.strptime(data['payment_date'], '%Y-%m-%d').date()
        
        payment = InvoicePayment(
            invoice_id=invoice_id,
            payment_date=payment_date,
            amount=data['amount'],
            payment_method=data.get('payment_method', 'Cash'),
            reference=data.get('reference')
        )
        session.add(payment)
        session.flush()
        
        # Get accounts
        cash_account = session.query(Account).filter(Account.name == 'Cash').first()
        ar_account = session.query(Account).filter(Account.name == 'Accounts Receivable').first()
        
        if not cash_account or not ar_account:
            return jsonify({'error': 'Required accounts not found'}), 400
        
        # Create transaction
        transaction = create_transaction(
            session, payment_date, f"Payment for Invoice {invoice.invoice_number}",
            data.get('reference', ''), 'AR', [
                {'account_id': cash_account.id, 'type': 'debit', 'amount': data['amount']},
                {'account_id': ar_account.id, 'type': 'credit', 'amount': data['amount']}
            ]
        )
        payment.transaction_id = transaction.id
        
        # Update customer balance
        customer = session.query(Customer).get(invoice.customer_id)
        if customer:
            customer.balance -= data['amount']
        
        # Update invoice status
        new_paid = paid_amount + data['amount']
        if new_paid >= invoice.total:
            invoice.status = 'Paid'
        else:
            invoice.status = 'Sent'
        
        session.commit()
        return jsonify({'message': 'Payment recorded'}), 201
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/invoices/aging', methods=['GET'])
def get_invoice_aging():
    """Get aging report for invoices"""
    session = get_session(engine)
    try:
        today = date.today()
        invoices = session.query(Invoice).options(joinedload(Invoice.customer), joinedload(Invoice.payments)).filter(
            Invoice.status.in_(['Sent', 'Overdue'])
        ).all()
        
        aging = {'0-30': [], '31-60': [], '61-90': [], '90+': []}
        
        for inv in invoices:
            paid = sum(p.amount for p in inv.payments)
            balance = inv.total - paid
            if balance <= 0:
                continue
            
            days_overdue = (today - inv.due_date).days
            customer_info = {
                'invoice_number': inv.invoice_number,
                'customer_name': inv.customer.name,
                'date': inv.date.isoformat(),
                'due_date': inv.due_date.isoformat(),
                'total': inv.total,
                'paid': paid,
                'balance': balance,
                'days_overdue': days_overdue
            }
            
            if days_overdue <= 30:
                aging['0-30'].append(customer_info)
            elif days_overdue <= 60:
                aging['31-60'].append(customer_info)
            elif days_overdue <= 90:
                aging['61-90'].append(customer_info)
            else:
                aging['90+'].append(customer_info)
            
            if days_overdue > 0 and inv.status != 'Overdue':
                inv.status = 'Overdue'
        
        session.commit()
        return jsonify(aging)
    finally:
        session.close()


# ==================== SUPPLIERS ====================

@app.route('/api/suppliers', methods=['GET'])
def get_suppliers():
    """Get all suppliers"""
    session = get_session(engine)
    try:
        suppliers = session.query(Supplier).order_by(Supplier.name).all()
        return jsonify([{
            'id': s.id,
            'name': s.name,
            'email': s.email,
            'phone': s.phone,
            'address': s.address,
            'payment_terms': s.payment_terms,
            'balance': s.balance
        } for s in suppliers])
    finally:
        session.close()


@app.route('/api/suppliers', methods=['POST'])
def create_supplier():
    """Create a new supplier"""
    data = request.json
    session = get_session(engine)
    try:
        supplier = Supplier(
            name=data['name'],
            email=data.get('email'),
            phone=data.get('phone'),
            address=data.get('address'),
            payment_terms=data.get('payment_terms', 30)
        )
        session.add(supplier)
        session.commit()
        log_audit(session, 'System', 'Create', 'suppliers', supplier.id, None, supplier.name)
        session.commit()
        return jsonify({
            'id': supplier.id,
            'name': supplier.name,
            'email': supplier.email,
            'phone': supplier.phone,
            'address': supplier.address,
            'payment_terms': supplier.payment_terms,
            'balance': 0.0
        }), 201
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/suppliers/<int:supplier_id>', methods=['PUT'])
def update_supplier(supplier_id):
    """Update a supplier"""
    data = request.json
    session = get_session(engine)
    try:
        supplier = session.query(Supplier).get(supplier_id)
        if not supplier:
            return jsonify({'error': 'Supplier not found'}), 404
        
        old_name = supplier.name
        supplier.name = data.get('name', supplier.name)
        supplier.email = data.get('email', supplier.email)
        supplier.phone = data.get('phone', supplier.phone)
        supplier.address = data.get('address', supplier.address)
        supplier.payment_terms = data.get('payment_terms', supplier.payment_terms)
        session.commit()
        log_audit(session, 'System', 'Update', 'suppliers', supplier_id, old_name, supplier.name)
        session.commit()
        return jsonify({'message': 'Supplier updated'}), 200
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/suppliers/<int:supplier_id>', methods=['DELETE'])
def delete_supplier(supplier_id):
    """Delete a supplier"""
    session = get_session(engine)
    try:
        supplier = session.query(Supplier).get(supplier_id)
        if not supplier:
            return jsonify({'error': 'Supplier not found'}), 404
        
        if supplier.balance != 0:
            return jsonify({'error': 'Cannot delete supplier with outstanding balance'}), 400
        
        session.delete(supplier)
        session.commit()
        return jsonify({'message': 'Supplier deleted'}), 200
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


# ==================== BILLS (AP) ====================

@app.route('/api/bills', methods=['GET'])
def get_bills():
    """Get all bills"""
    session = get_session(engine)
    try:
        bills = session.query(Bill).options(joinedload(Bill.supplier)).order_by(Bill.date.desc()).all()
        result = []
        for bill in bills:
            paid_amount = sum(p.amount for p in bill.payments)
            result.append({
                'id': bill.id,
                'bill_number': bill.bill_number,
                'supplier_id': bill.supplier_id,
                'supplier_name': bill.supplier.name,
                'date': bill.date.isoformat(),
                'due_date': bill.due_date.isoformat(),
                'amount': bill.amount,
                'tax': bill.tax,
                'total': bill.total,
                'paid_amount': paid_amount,
                'balance': bill.total - paid_amount,
                'status': bill.status
            })
        return jsonify(result)
    finally:
        session.close()


@app.route('/api/bills', methods=['POST'])
def create_bill():
    """Create a new bill"""
    data = request.json
    session = get_session(engine)
    try:
        # Generate bill number
        last_bill = session.query(Bill).order_by(Bill.id.desc()).first()
        bill_num = f"BILL-{datetime.now().year}-{str((last_bill.id if last_bill else 0) + 1).zfill(5)}"
        
        bill_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        supplier = session.query(Supplier).get(data['supplier_id'])
        due_date = bill_date + timedelta(days=supplier.payment_terms)
        total = data['amount'] + data.get('tax', 0.0)
        
        bill = Bill(
            bill_number=bill_num,
            supplier_id=data['supplier_id'],
            date=bill_date,
            due_date=due_date,
            amount=data['amount'],
            tax=data.get('tax', 0.0),
            total=total,
            description=data.get('description'),
            status='Received'
        )
        session.add(bill)
        session.flush()
        
        # Get AP account
        ap_account = session.query(Account).filter(Account.name == 'Accounts Payable').first()
        expense_account = session.query(Account).filter(Account.name == 'Operating Expenses').first()
        
        if not ap_account or not expense_account:
            return jsonify({'error': 'Required accounts not found. Please set up chart of accounts.'}), 400
        
        # Create transaction
        postings = [
            {'account_id': expense_account.id, 'type': 'debit', 'amount': data['amount']},
            {'account_id': ap_account.id, 'type': 'credit', 'amount': total}
        ]
        if data.get('tax', 0) > 0:
            tax_account = session.query(Account).filter(Account.name == 'Tax Payable').first()
            if tax_account:
                postings.append({'account_id': tax_account.id, 'type': 'credit', 'amount': data['tax']})
        
        transaction = create_transaction(
            session, bill_date, f"Bill {bill_num} - {data.get('description', '')}",
            bill_num, 'AP', postings
        )
        bill.transaction_id = transaction.id
        
        # Update supplier balance
        supplier.balance += total
        
        session.commit()
        log_audit(session, 'System', 'Create', 'bills', bill.id, None, bill_num)
        session.commit()
        
        return jsonify({
            'id': bill.id,
            'bill_number': bill.bill_number,
            'total': bill.total
        }), 201
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/bills/<int:bill_id>/payments', methods=['POST'])
def record_bill_payment(bill_id):
    """Record payment for a bill"""
    data = request.json
    session = get_session(engine)
    try:
        bill = session.query(Bill).get(bill_id)
        if not bill:
            return jsonify({'error': 'Bill not found'}), 404
        
        paid_amount = sum(p.amount for p in bill.payments)
        if paid_amount + data['amount'] > bill.total:
            return jsonify({'error': 'Payment amount exceeds bill total'}), 400
        
        payment_date = datetime.strptime(data['payment_date'], '%Y-%m-%d').date()
        
        payment = BillPayment(
            bill_id=bill_id,
            payment_date=payment_date,
            amount=data['amount'],
            payment_method=data.get('payment_method', 'Cash'),
            reference=data.get('reference')
        )
        session.add(payment)
        session.flush()
        
        # Get accounts
        cash_account = session.query(Account).filter(Account.name == 'Cash').first()
        ap_account = session.query(Account).filter(Account.name == 'Accounts Payable').first()
        
        if not cash_account or not ap_account:
            return jsonify({'error': 'Required accounts not found'}), 400
        
        # Create transaction
        transaction = create_transaction(
            session, payment_date, f"Payment for Bill {bill.bill_number}",
            data.get('reference', ''), 'AP', [
                {'account_id': ap_account.id, 'type': 'debit', 'amount': data['amount']},
                {'account_id': cash_account.id, 'type': 'credit', 'amount': data['amount']}
            ]
        )
        payment.transaction_id = transaction.id
        
        # Update supplier balance
        supplier = session.query(Supplier).get(bill.supplier_id)
        if supplier:
            supplier.balance -= data['amount']
        
        # Update bill status
        new_paid = paid_amount + data['amount']
        if new_paid >= bill.total:
            bill.status = 'Paid'
        else:
            bill.status = 'Received'
        
        session.commit()
        return jsonify({'message': 'Payment recorded'}), 201
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/bills/aging', methods=['GET'])
def get_bill_aging():
    """Get aging report for bills"""
    session = get_session(engine)
    try:
        today = date.today()
        bills = session.query(Bill).options(joinedload(Bill.supplier), joinedload(Bill.payments)).filter(
            Bill.status.in_(['Received', 'Overdue'])
        ).all()
        
        aging = {'0-30': [], '31-60': [], '61-90': [], '90+': []}
        
        for bill in bills:
            paid = sum(p.amount for p in bill.payments)
            balance = bill.total - paid
            if balance <= 0:
                continue
            
            days_overdue = (today - bill.due_date).days
            supplier_info = {
                'bill_number': bill.bill_number,
                'supplier_name': bill.supplier.name,
                'date': bill.date.isoformat(),
                'due_date': bill.due_date.isoformat(),
                'total': bill.total,
                'paid': paid,
                'balance': balance,
                'days_overdue': days_overdue
            }
            
            if days_overdue <= 30:
                aging['0-30'].append(supplier_info)
            elif days_overdue <= 60:
                aging['31-60'].append(supplier_info)
            elif days_overdue <= 90:
                aging['61-90'].append(supplier_info)
            else:
                aging['90+'].append(supplier_info)
            
            if days_overdue > 0 and bill.status != 'Overdue':
                bill.status = 'Overdue'
        
        session.commit()
        return jsonify(aging)
    finally:
        session.close()


# ==================== JOURNAL ENTRIES ====================

@app.route('/api/journal', methods=['GET'])
def get_journal_entries():
    """Get all journal entries"""
    session = get_session(engine)
    try:
        transactions = session.query(Transaction).filter(
            Transaction.transaction_type == 'Journal'
        ).order_by(Transaction.date.desc()).all()
        
        result = []
        for txn in transactions:
            postings = []
            for posting in txn.postings:
                if posting.debit_account_id:
                    postings.append({
                        'account_id': posting.debit_account_id,
                        'account_name': posting.debit_account.name,
                        'amount': posting.amount,
                        'type': 'debit'
                    })
                if posting.credit_account_id:
                    postings.append({
                        'account_id': posting.credit_account_id,
                        'account_name': posting.credit_account.name,
                        'amount': posting.amount,
                        'type': 'credit'
                    })
            
            result.append({
                'id': txn.id,
                'date': txn.date.isoformat(),
                'description': txn.description,
                'reference': txn.reference,
                'postings': postings,
                'created_by': txn.created_by
            })
        
        return jsonify(result)
    finally:
        session.close()


@app.route('/api/journal/<int:entry_id>', methods=['GET'])
def get_journal_entry(entry_id):
    """Get a specific journal entry by ID"""
    session = get_session(engine)
    try:
        transaction = session.query(Transaction).filter(
            Transaction.id == entry_id,
            Transaction.transaction_type == 'Journal'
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
                    'amount': posting.amount,
                    'type': 'debit'
                })
            if posting.credit_account_id:
                postings.append({
                    'account_id': posting.credit_account_id,
                    'account_code': posting.credit_account.account_code,
                    'account_name': posting.credit_account.name,
                    'subsidiary': posting.subsidiary,
                    'amount': posting.amount,
                    'type': 'credit'
                })
        
        result = {
            'id': transaction.id,
            'date': transaction.date.isoformat(),
            'description': transaction.description,
            'reference': transaction.reference,
            'payable_name': transaction.payable_name if hasattr(transaction, 'payable_name') else '',
            'check_number': transaction.check_number if hasattr(transaction, 'check_number') else '',
            'postings': postings,
            'created_by': transaction.created_by
        }
        
        return jsonify(result)
    finally:
        session.close()


@app.route('/api/journal/<int:entry_id>', methods=['PUT'])
def update_journal_entry(entry_id):
    """Update an existing journal entry"""
    data = request.json
    session = get_session(engine)
    try:
        # Find the existing transaction (load postings for reversal)
        transaction = session.query(Transaction).filter(
            Transaction.id == entry_id,
            Transaction.transaction_type == 'Journal'
        ).first()
        
        if not transaction:
            return jsonify({'error': 'Journal entry not found'}), 404
        
        # Reverse account balances for existing postings (must do before deleting)
        for posting in list(transaction.postings):
            if posting.debit_account_id:
                apply_posting_to_balance(session, posting.debit_account_id, posting.amount, is_debit=True, reverse=True)
            if posting.credit_account_id:
                apply_posting_to_balance(session, posting.credit_account_id, posting.amount, is_debit=False, reverse=True)
        
        session.query(Posting).filter(Posting.transaction_id == entry_id).delete()
        
        # Update transaction details
        transaction.date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        transaction.description = data['description']
        transaction.reference = data.get('reference', '')
        
        # Create new postings and apply to account balances
        for posting_data in data['postings']:
            is_debit = posting_data['type'] == 'debit'
            account_id = posting_data['account_id']
            amount = float(posting_data['amount'])
            posting = Posting(
                transaction_id=transaction.id,
                debit_account_id=account_id if is_debit else None,
                credit_account_id=account_id if not is_debit else None,
                amount=amount,
                subsidiary=posting_data.get('subsidiary', '')
            )
            session.add(posting)
            apply_posting_to_balance(session, account_id, amount, is_debit, reverse=False)
        
        session.commit()
        return jsonify({'message': 'Journal entry updated successfully', 'id': transaction.id})
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/journal', methods=['POST'])
def create_journal_entry():
    """Create a manual journal entry"""
    data = request.json
    session = get_session(engine)
    try:
        txn_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        
        postings_data = []
        for p in data['postings']:
            postings_data.append({
                'account_id': p['account_id'],
                'type': p['type'],
                'amount': float(p['amount']),
                'subsidiary': p.get('subsidiary', '')
            })
        
        transaction = create_transaction(
            session, txn_date, data['description'],
            data.get('reference', ''), 'Journal', postings_data, data.get('created_by', 'System')
        )
        
        session.commit()
        log_audit(session, data.get('created_by', 'System'), 'Create', 'transactions', transaction.id, None, data['description'])
        session.commit()
        
        return jsonify({
            'id': transaction.id,
            'date': transaction.date.isoformat(),
            'description': transaction.description
        }), 201
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/journal/<int:entry_id>', methods=['DELETE'])
def delete_journal_entry(entry_id):
    """Delete a journal entry"""
    session = get_session(engine)
    try:
        transaction = session.query(Transaction).filter(
            Transaction.id == entry_id,
            Transaction.transaction_type == 'Journal'
        ).first()
        
        if not transaction:
            return jsonify({'error': 'Journal entry not found'}), 404
        
        description = transaction.description
        
        # Reverse account balances before deleting (same as delete_transaction)
        for posting in transaction.postings:
            if posting.debit_account_id:
                apply_posting_to_balance(session, posting.debit_account_id, posting.amount, is_debit=True, reverse=True)
            if posting.credit_account_id:
                apply_posting_to_balance(session, posting.credit_account_id, posting.amount, is_debit=False, reverse=True)
        
        session.delete(transaction)
        
        log_audit(session, 'System', 'Delete', 'transactions', entry_id, description, None)
        session.commit()
        
        return jsonify({'message': 'Journal entry deleted successfully'}), 200
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


# ==================== TRANSACTIONS (General Ledger) ====================

@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    """Get all transactions"""
    session = get_session(engine)
    try:
        transactions = session.query(Transaction).order_by(Transaction.date.desc(), Transaction.id.desc()).all()
        result = []
        for txn in transactions:
            postings = []
            for posting in txn.postings:
                if posting.debit_account_id:
                    postings.append({
                        'account_id': posting.debit_account_id,
                        'account_name': posting.debit_account.name,
                        'amount': posting.amount,
                        'type': 'debit'
                    })
                if posting.credit_account_id:
                    postings.append({
                        'account_id': posting.credit_account_id,
                        'account_name': posting.credit_account.name,
                        'amount': posting.amount,
                        'type': 'credit'
                    })
            
            result.append({
                'id': txn.id,
                'date': txn.date.isoformat(),
                'description': txn.description,
                'reference': txn.reference,
                'transaction_type': txn.transaction_type,
                'postings': postings,
                'created_by': txn.created_by
            })
        return jsonify(result)
    finally:
        session.close()


@app.route('/api/transactions/<int:transaction_id>', methods=['DELETE'])
def delete_transaction(transaction_id):
    """Delete a transaction (only if period not closed)"""
    session = get_session(engine)
    try:
        transaction = session.query(Transaction).get(transaction_id)
        if not transaction:
            return jsonify({'error': 'Transaction not found'}), 404
        
        if transaction.period and transaction.period.is_closed:
            return jsonify({'error': 'Cannot delete transaction in closed period'}), 400
        
        # Reverse account balances (same convention as create_transaction)
        for posting in transaction.postings:
            if posting.debit_account_id:
                apply_posting_to_balance(session, posting.debit_account_id, posting.amount, is_debit=True, reverse=True)
            if posting.credit_account_id:
                apply_posting_to_balance(session, posting.credit_account_id, posting.amount, is_debit=False, reverse=True)
        
        session.delete(transaction)
        session.commit()
        return jsonify({'message': 'Transaction deleted'}), 200
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


# ==================== REPORTS ====================

@app.route('/api/reports/trial-balance', methods=['GET'])
def get_trial_balance():
    """Get trial balance report. Optional: as_of_date=YYYY-MM-DD for balances as of that date."""
    as_of_date = _parse_date(request.args.get('as_of_date'))
    session = get_session(engine)
    try:
        accounts = session.query(Account).filter(Account.is_active == True).order_by(Account.account_code).all()
        result = []
        total_debits = 0.0
        total_credits = 0.0
        
        for acc in accounts:
            if as_of_date is not None:
                balance = get_balance_from_postings(session, acc.id, acc.type, on_or_before_date=as_of_date)
            else:
                balance = acc.balance
            if acc.type in DEBIT_NATURAL_TYPES:
                debit = balance if balance > 0 else 0.0
                credit = -balance if balance < 0 else 0.0
            else:
                credit = balance if balance > 0 else 0.0
                debit = -balance if balance < 0 else 0.0
            if abs(debit) < 0.001:
                debit = 0.0
            if abs(credit) < 0.001:
                credit = 0.0
            if debit != 0 or credit != 0:
                result.append({
                    'account_code': acc.account_code,
                    'account_name': acc.name,
                    'debit': debit,
                    'credit': credit
                })
                total_debits += debit
                total_credits += credit
        
        return jsonify({
            'accounts': result,
            'total_debits': total_debits,
            'total_credits': total_credits,
            'balanced': abs(total_debits - total_credits) < 0.01,
            'as_of_date': as_of_date.isoformat() if as_of_date else None
        })
    finally:
        session.close()


@app.route('/api/reports/income-statement', methods=['GET'])
def get_income_statement():
    """Get income statement (P&L). Optional: start_date=YYYY-MM-DD, end_date=YYYY-MM-DD (inclusive)."""
    start_date = _parse_date(request.args.get('start_date'))
    end_date = _parse_date(request.args.get('end_date'))
    use_date_range = start_date is not None or end_date is not None
    if use_date_range and end_date is None:
        end_date = date.today()
    if use_date_range and start_date is None:
        start_date = date(2000, 1, 1)  # far past if only end given
    
    session = get_session(engine)
    try:
        income_accounts = session.query(Account).filter(
            Account.type == 'Income', Account.is_active == True
        ).all()
        expense_accounts = session.query(Account).filter(
            Account.type == 'Expense', Account.is_active == True
        ).all()
        
        if use_date_range:
            total_income = sum(
                get_balance_from_postings(session, acc.id, acc.type, start_date=start_date, end_date=end_date)
                for acc in income_accounts
            )
            total_expenses = sum(
                get_balance_from_postings(session, acc.id, acc.type, start_date=start_date, end_date=end_date)
                for acc in expense_accounts
            )
            income_list = [
                {'name': acc.name, 'amount': get_balance_from_postings(session, acc.id, acc.type, start_date=start_date, end_date=end_date)}
                for acc in income_accounts
            ]
            expense_list = [
                {'name': acc.name, 'amount': get_balance_from_postings(session, acc.id, acc.type, start_date=start_date, end_date=end_date)}
                for acc in expense_accounts
            ]
        else:
            total_income = sum(acc.balance for acc in income_accounts)
            total_expenses = sum(acc.balance for acc in expense_accounts)
            income_list = [{'name': acc.name, 'amount': acc.balance} for acc in income_accounts if acc.balance != 0]
            expense_list = [{'name': acc.name, 'amount': acc.balance} for acc in expense_accounts if acc.balance != 0]
        
        net_income = total_income - total_expenses
        income_list = [x for x in income_list if abs(x['amount']) > 0.001]
        expense_list = [x for x in expense_list if abs(x['amount']) > 0.001]
        
        return jsonify({
            'start_date': start_date.isoformat() if start_date else None,
            'end_date': end_date.isoformat() if end_date else None,
            'income': income_list,
            'expenses': expense_list,
            'total_income': total_income,
            'total_expenses': total_expenses,
            'net_income': net_income
        })
    finally:
        session.close()


@app.route('/api/reports/balance-sheet', methods=['GET'])
def get_balance_sheet():
    """Get balance sheet. Optional: as_of_date=YYYY-MM-DD for position as of that date."""
    as_of_date = _parse_date(request.args.get('as_of_date'))
    session = get_session(engine)
    try:
        assets = session.query(Account).filter(
            Account.type == 'Asset', Account.is_active == True
        ).all()
        liabilities = session.query(Account).filter(
            Account.type == 'Liability', Account.is_active == True
        ).all()
        equity_accounts = session.query(Account).filter(
            Account.type == 'Equity', Account.is_active == True
        ).all()
        income_accounts = session.query(Account).filter(Account.type == 'Income', Account.is_active == True).all()
        expense_accounts = session.query(Account).filter(Account.type == 'Expense', Account.is_active == True).all()
        
        if as_of_date is not None:
            total_assets = sum(
                get_balance_from_postings(session, acc.id, acc.type, on_or_before_date=as_of_date) for acc in assets
            )
            total_liabilities = sum(
                get_balance_from_postings(session, acc.id, acc.type, on_or_before_date=as_of_date) for acc in liabilities
            )
            total_equity = sum(
                get_balance_from_postings(session, acc.id, acc.type, on_or_before_date=as_of_date) for acc in equity_accounts
            )
            net_income_to_date = sum(
                get_balance_from_postings(session, acc.id, acc.type, on_or_before_date=as_of_date) for acc in income_accounts
            ) - sum(
                get_balance_from_postings(session, acc.id, acc.type, on_or_before_date=as_of_date) for acc in expense_accounts
            )
            asset_list = [
                {'name': acc.name, 'amount': get_balance_from_postings(session, acc.id, acc.type, on_or_before_date=as_of_date)}
                for acc in assets
            ]
            liability_list = [
                {'name': acc.name, 'amount': get_balance_from_postings(session, acc.id, acc.type, on_or_before_date=as_of_date)}
                for acc in liabilities
            ]
            equity_list = [
                {'name': acc.name, 'amount': get_balance_from_postings(session, acc.id, acc.type, on_or_before_date=as_of_date)}
                for acc in equity_accounts
            ]
        else:
            total_assets = sum(acc.balance for acc in assets)
            total_liabilities = sum(acc.balance for acc in liabilities)
            total_equity = sum(acc.balance for acc in equity_accounts)
            net_income_to_date = sum(acc.balance for acc in income_accounts) - sum(acc.balance for acc in expense_accounts)
            asset_list = [{'name': acc.name, 'amount': acc.balance} for acc in assets if acc.balance != 0]
            liability_list = [{'name': acc.name, 'amount': acc.balance} for acc in liabilities if acc.balance != 0]
            equity_list = [{'name': acc.name, 'amount': acc.balance} for acc in equity_accounts if acc.balance != 0]
        
        total_equity += net_income_to_date
        asset_list = [x for x in asset_list if abs(x['amount']) > 0.001]
        liability_list = [x for x in liability_list if abs(x['amount']) > 0.001]
        equity_list = [x for x in equity_list if abs(x['amount']) > 0.001]
        equity_list.append({'name': 'Net income (to date)', 'amount': net_income_to_date})
        
        return jsonify({
            'as_of_date': as_of_date.isoformat() if as_of_date else None,
            'assets': asset_list,
            'liabilities': liability_list,
            'equity': equity_list,
            'total_assets': total_assets,
            'total_liabilities': total_liabilities,
            'total_equity': total_equity,
            'net_income_to_date': net_income_to_date,
            'balanced': abs(total_assets - (total_liabilities + total_equity)) < 0.01
        })
    finally:
        session.close()


@app.route('/api/reports/account-ledger/<int:account_id>', methods=['GET'])
def get_account_ledger(account_id):
    """Get ledger for a specific account"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    session = get_session(engine)
    try:
        account = session.query(Account).get(account_id)
        if not account:
            return jsonify({'error': 'Account not found'}), 404
        
        # Get all postings for this account
        postings = session.query(Posting).filter(
            or_(Posting.debit_account_id == account_id, Posting.credit_account_id == account_id)
        ).join(Transaction).order_by(Transaction.date, Transaction.id).all()
        
        result = []
        running_balance = 0.0
        
        for posting in postings:
            if posting.debit_account_id == account_id:
                running_balance += posting.amount
                entry_type = 'Debit'
                amount_display = posting.amount
            else:
                running_balance -= posting.amount
                entry_type = 'Credit'
                amount_display = -posting.amount
            
            result.append({
                'date': posting.transaction.date.isoformat(),
                'description': posting.transaction.description,
                'reference': posting.transaction.reference,
                'type': entry_type,
                'amount': amount_display,
                'balance': running_balance,
                'subsidiary': posting.subsidiary or ''
            })
        
        return jsonify({
            'account_id': account_id,
            'account_name': account.name,
            'account_code': account.account_code,
            'entries': result,
            'current_balance': account.balance
        })
    finally:
        session.close()


# ==================== ADMIN ====================

@app.route('/api/admin/recompute-balances', methods=['POST'])
def api_recompute_balances():
    """Recompute all account balances from postings (fixes existing data after balance-logic change)."""
    session = get_session(engine)
    try:
        result = recompute_all_account_balances(session)
        session.commit()
        return jsonify({
            'message': 'Account balances recomputed from postings.',
            'updated_count': result['updated_count'],
            'total_accounts': result['total_accounts']
        })
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()


# ==================== DASHBOARD ====================

@app.route('/api/dashboard', methods=['GET'])
def get_dashboard():
    """Get dashboard statistics"""
    session = get_session(engine)
    try:
        # Account balances by type
        assets = session.query(func.sum(Account.balance)).filter(
            Account.type == 'Asset', Account.is_active == True
        ).scalar() or 0.0
        liabilities = session.query(func.sum(Account.balance)).filter(
            Account.type == 'Liability', Account.is_active == True
        ).scalar() or 0.0
        income = session.query(func.sum(Account.balance)).filter(
            Account.type == 'Income', Account.is_active == True
        ).scalar() or 0.0
        expenses = session.query(func.sum(Account.balance)).filter(
            Account.type == 'Expense', Account.is_active == True
        ).scalar() or 0.0
        
        # Transaction count
        transaction_count = session.query(Transaction).count()
        
        # AR/AP balances
        ar_balance = session.query(func.sum(Customer.balance)).scalar() or 0.0
        ap_balance = session.query(func.sum(Supplier.balance)).scalar() or 0.0
        
        # Overdue invoices/bills
        today = date.today()
        overdue_invoices = session.query(Invoice).filter(
            Invoice.status.in_(['Sent', 'Overdue']),
            Invoice.due_date < today
        ).count()
        
        overdue_bills = session.query(Bill).filter(
            Bill.status.in_(['Received', 'Overdue']),
            Bill.due_date < today
        ).count()
        
        net_worth = assets - liabilities
        profit_loss = income - expenses
        
        # Cash balance: sum of Asset accounts with "Cash" in name (for dashboard)
        cash_balance = session.query(func.sum(Account.balance)).filter(
            Account.type == 'Asset',
            Account.is_active == True,
            Account.name.ilike('%cash%')
        ).scalar() or 0.0
        
        return jsonify({
            'assets': assets,
            'liabilities': liabilities,
            'income': income,
            'expenses': expenses,
            'net_worth': net_worth,
            'profit_loss': profit_loss,
            'transaction_count': transaction_count,
            'ar_balance': ar_balance,
            'ap_balance': ap_balance,
            'overdue_invoices': overdue_invoices,
            'overdue_bills': overdue_bills,
            'balances': {
                'cash_balance': cash_balance,
                'net_income': profit_loss,
                'total_income': income,
                'total_expenses': expenses,
                'total_assets': assets,
                'total_liabilities': liabilities,
                'net_worth': net_worth,
            }
        })
    finally:
        session.close()


# ==================== EXCEL IMPORT ====================

@app.route('/api/import/excel', methods=['POST'])
def import_excel():
    """Import data from Excel file (.xlsm, .xlsx)"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not (file.filename.endswith('.xlsx') or file.filename.endswith('.xlsm')):
        return jsonify({'error': 'Only Excel files (.xlsx, .xlsm) are supported'}), 400
    
    try:
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Read Excel file
        wb = openpyxl.load_workbook(filepath, data_only=True)
        session = get_session(engine)
        
        imported = {
            'accounts': 0,
            'customers': 0,
            'suppliers': 0,
            'transactions': 0,
            'invoices': 0,
            'bills': 0
        }
        
        try:
            # Import Accounts (Sheet name: "Accounts" or "Chart of Accounts")
            for sheet_name in ['Accounts', 'Chart of Accounts', 'accounts', 'CHART OF ACCOUNTS']:
                if sheet_name in wb.sheetnames:
                    df = pd.read_excel(filepath, sheet_name=sheet_name)
                    for _, row in df.iterrows():
                        try:
                            # Handle various column name formats
                            account_code = str(row.get('ACCOUNT COL', row.get('ACCOUNT CODE', row.get('Code', row.get('Account Code', '')))))
                            account_title = str(row.get('ACCOUNT TITLE', row.get('Account Title', row.get('Name', row.get('Account Name', '')))))
                            account_class = str(row.get('ACCOUNT CLASSIFICATION', row.get('Account Classification', row.get('Type', row.get('Account Type', '')))))
                            
                            # Skip empty rows
                            if pd.isna(account_code) or pd.isna(account_title) or account_title.strip() == '':
                                continue
                            
                            # Map Account Classification to Type
                            type_mapping = {
                                'Current Asset': 'Asset',
                                'Noncurrent Asset': 'Asset',
                                'Contra Noncurrent Asset': 'Asset',
                                'Current Liabilities': 'Liability',
                                'Noncurrent Liabilities': 'Liability',
                                'Equity': 'Equity',
                                'Income': 'Income',
                                'Expense': 'Expense',
                                'Revenue': 'Income',
                                'Cost of Sales': 'Expense',
                                'Operating Expense': 'Expense'
                            }
                            
                            # Determine account type from classification or FS Account
                            account_type = 'Asset'  # default
                            if account_class:
                                account_type = type_mapping.get(account_class, 'Asset')
                            else:
                                # Try to infer from FS Account column
                                fs_account = str(row.get('FS ACCOUNT', row.get('FS Account', '')))
                                if 'BALANCE SHEET' in fs_account.upper():
                                    # Check if it's liability or equity
                                    if 'LIABILITY' in account_class.upper() or 'PAYABLE' in account_title.upper():
                                        account_type = 'Liability'
                                    elif 'EQUITY' in account_class.upper():
                                        account_type = 'Equity'
                                    else:
                                        account_type = 'Asset'
                                elif 'INCOME' in fs_account.upper() or 'REVENUE' in fs_account.upper():
                                    account_type = 'Income'
                                elif 'EXPENSE' in fs_account.upper() or 'COST' in fs_account.upper():
                                    account_type = 'Expense'
                            
                            # Get balance if available, otherwise 0
                            balance = float(row.get('Balance', row.get('BALANCE', 0))) if pd.notna(row.get('Balance', row.get('BALANCE', 0))) else 0.0
                            
                            account = Account(
                                account_code=account_code.strip(),
                                name=account_title.strip(),
                                type=account_type,
                                balance=balance
                            )
                            session.add(account)
                            imported['accounts'] += 1
                        except Exception as e:
                            continue
                    break
            
            # Import Customers (Sheet name: "Customers")
            if 'Customers' in wb.sheetnames or 'customers' in wb.sheetnames:
                sheet_name = 'Customers' if 'Customers' in wb.sheetnames else 'customers'
                df = pd.read_excel(filepath, sheet_name=sheet_name)
                for _, row in df.iterrows():
                    try:
                        customer = Customer(
                            name=str(row.get('Name', row.get('Customer Name', ''))),
                            email=str(row.get('Email', '')) if pd.notna(row.get('Email')) else None,
                            phone=str(row.get('Phone', '')) if pd.notna(row.get('Phone')) else None,
                            address=str(row.get('Address', '')) if pd.notna(row.get('Address')) else None,
                            credit_limit=float(row.get('Credit Limit', 0))
                        )
                        session.add(customer)
                        imported['customers'] += 1
                    except Exception as e:
                        continue
            
            # Import Suppliers (Sheet name: "Suppliers")
            if 'Suppliers' in wb.sheetnames or 'suppliers' in wb.sheetnames:
                sheet_name = 'Suppliers' if 'Suppliers' in wb.sheetnames else 'suppliers'
                df = pd.read_excel(filepath, sheet_name=sheet_name)
                for _, row in df.iterrows():
                    try:
                        supplier = Supplier(
                            name=str(row.get('Name', row.get('Supplier Name', ''))),
                            email=str(row.get('Email', '')) if pd.notna(row.get('Email')) else None,
                            phone=str(row.get('Phone', '')) if pd.notna(row.get('Phone')) else None,
                            address=str(row.get('Address', '')) if pd.notna(row.get('Address')) else None,
                            payment_terms=int(row.get('Payment Terms', 30))
                        )
                        session.add(supplier)
                        imported['suppliers'] += 1
                    except Exception as e:
                        continue
            
            # Import Transactions (Sheet name: "Transactions" or "Journal")
            for sheet_name in ['Transactions', 'Journal', 'transactions', 'journal']:
                if sheet_name in wb.sheetnames:
                    df = pd.read_excel(filepath, sheet_name=sheet_name)
                    for _, row in df.iterrows():
                        try:
                            txn_date = pd.to_datetime(row.get('Date', datetime.now())).date()
                            description = str(row.get('Description', row.get('Memo', '')))
                            reference = str(row.get('Reference', '')) if pd.notna(row.get('Reference')) else ''
                            
                            # Get account names/IDs
                            debit_account_name = str(row.get('Debit Account', row.get('Account Debit', '')))
                            credit_account_name = str(row.get('Credit Account', row.get('Account Credit', '')))
                            amount = float(row.get('Amount', 0))
                            
                            if amount > 0:
                                # Find accounts
                                debit_account = session.query(Account).filter(Account.name == debit_account_name).first()
                                credit_account = session.query(Account).filter(Account.name == credit_account_name).first()
                                
                                if debit_account and credit_account:
                                    postings = [
                                        {'account_id': debit_account.id, 'type': 'debit', 'amount': amount},
                                        {'account_id': credit_account.id, 'type': 'credit', 'amount': amount}
                                    ]
                                    create_transaction(session, txn_date, description, reference, 'Journal', postings)
                                    imported['transactions'] += 1
                        except Exception as e:
                            continue
                    break
            
            session.commit()
            
            # Clean up uploaded file
            os.remove(filepath)
            
            return jsonify({
                'message': 'Import completed successfully',
                'imported': imported
            }), 200
            
        except Exception as e:
            session.rollback()
            if os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({'error': f'Error importing data: {str(e)}'}), 400
        finally:
            session.close()
            
    except Exception as e:
        return jsonify({'error': f'Error reading Excel file: {str(e)}'}), 400


@app.route('/api/import/template', methods=['GET'])
def download_template():
    """Download Excel template for import"""
    try:
        # Create a template Excel file
        wb = openpyxl.Workbook()
        
        # Accounts sheet
        ws_accounts = wb.active
        ws_accounts.title = "CHART OF ACCOUNTS"
        ws_accounts.append(['ACCOUNT COL', 'ACCOUNT TITLE', 'FS ACCOUNT', 'ACCOUNT CLASSIFICATION', 'ACCOUNT GROUP', 'NORMAL BALANCE'])
        ws_accounts.append(['10000', 'Cash Over (Short)', 'BALANCE SHEET', 'Current Asset', '1. Cash', 'DEBIT'])
        ws_accounts.append(['10001', 'Petty Cash Fund', 'BALANCE SHEET', 'Current Asset', '1. Cash', 'DEBIT'])
        ws_accounts.append(['10101', 'Accounts Receivable', 'BALANCE SHEET', 'Current Asset', '2. Trade and Other Receivables', 'DEBIT'])
        ws_accounts.append(['20001', 'Accounts Payable', 'BALANCE SHEET', 'Current Liabilities', '7. Trade and Other Payables', 'CREDIT'])
        
        # Customers sheet
        ws_customers = wb.create_sheet("Customers")
        ws_customers.append(['Name', 'Email', 'Phone', 'Address', 'Credit Limit'])
        ws_customers.append(['Sample Customer', 'customer@example.com', '123-456-7890', 'Address', 10000])
        
        # Suppliers sheet
        ws_suppliers = wb.create_sheet("Suppliers")
        ws_suppliers.append(['Name', 'Email', 'Phone', 'Address', 'Payment Terms'])
        ws_suppliers.append(['Sample Supplier', 'supplier@example.com', '123-456-7890', 'Address', 30])
        
        # Transactions sheet
        ws_transactions = wb.create_sheet("Transactions")
        ws_transactions.append(['Date', 'Description', 'Reference', 'Debit Account', 'Credit Account', 'Amount'])
        ws_transactions.append([datetime.now().date(), 'Sample Transaction', 'REF001', 'Cash', 'Sales Revenue', 1000])
        
        template_path = os.path.join(app.config['UPLOAD_FOLDER'], 'import_template.xlsx')
        wb.save(template_path)
        
        from flask import send_file
        return send_file(template_path, as_attachment=True, download_name='accounting_import_template.xlsx')
    except Exception as e:
        return jsonify({'error': str(e)}), 400


# ==================== SUBSIDIARIES ====================

@app.route('/api/subsidiaries', methods=['GET'])
def get_subsidiaries():
    """Get all subsidiaries"""
    session = get_session(engine)
    try:
        subsidiaries = session.query(Subsidiary).options(joinedload(Subsidiary.account)).all()
        result = []
        for sub in subsidiaries:
            result.append({
                'id': sub.id,
                'account_id': sub.account_id,
                'account_name': sub.account.name if sub.account else None,
                'account_code': sub.account.account_code if sub.account else None,
                'subcode': sub.subcode,
                'name': sub.name,
                'is_active': sub.is_active
            })
        return jsonify(result)
    finally:
        session.close()


@app.route('/api/subsidiaries', methods=['POST'])
def create_subsidiary():
    """Create a new subsidiary"""
    data = request.json
    session = get_session(engine)
    try:
        subsidiary = Subsidiary(
            account_id=data.get('account_id'),
            subcode=data['subcode'],
            name=data['name'],
            is_active=data.get('is_active', True)
        )
        session.add(subsidiary)
        session.commit()
        return jsonify({
            'id': subsidiary.id,
            'account_id': subsidiary.account_id,
            'subcode': subsidiary.subcode,
            'name': subsidiary.name,
            'is_active': subsidiary.is_active
        }), 201
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/subsidiaries/<int:subsidiary_id>', methods=['DELETE'])
def delete_subsidiary(subsidiary_id):
    """Delete a subsidiary"""
    session = get_session(engine)
    try:
        subsidiary = session.query(Subsidiary).get(subsidiary_id)
        if not subsidiary:
            return jsonify({'error': 'Subsidiary not found'}), 404
        
        session.delete(subsidiary)
        session.commit()
        return jsonify({'message': 'Subsidiary deleted'}), 200
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


# ==================== ACCOUNT-SUBSIDIARY LINKS ====================

@app.route('/api/accounts/<int:account_id>/subsidiaries', methods=['GET'])
def get_account_subsidiaries(account_id):
    """Get all subsidiaries linked to an account"""
    session = get_session(engine)
    try:
        account = session.query(Account).get(account_id)
        if not account:
            return jsonify({'error': 'Account not found'}), 404
        
        # Get subsidiaries linked via many-to-many relationship
        linked_subsidiaries = session.query(Subsidiary).join(
            account_subsidiary_links
        ).filter(
            account_subsidiary_links.c.account_id == account_id
        ).all()
        
        # Also get subsidiaries that have this account as primary account_id
        primary_subsidiaries = session.query(Subsidiary).filter(
            Subsidiary.account_id == account_id
        ).all()
        
        # Combine and deduplicate
        all_subsidiaries = {sub.id: sub for sub in linked_subsidiaries}
        for sub in primary_subsidiaries:
            all_subsidiaries[sub.id] = sub
        
        result = []
        for sub in all_subsidiaries.values():
            result.append({
                'id': sub.id,
                'subcode': sub.subcode,
                'name': sub.name,
                'is_active': sub.is_active,
                'is_linked': True
            })
        
        return jsonify(result)
    finally:
        session.close()


@app.route('/api/accounts/<int:account_id>/subsidiaries', methods=['POST'])
def link_account_subsidiary(account_id):
    """Link a subsidiary to an account"""
    data = request.json
    session = get_session(engine)
    try:
        account = session.query(Account).get(account_id)
        if not account:
            return jsonify({'error': 'Account not found'}), 404
        
        subsidiary_id = data.get('subsidiary_id')
        if not subsidiary_id:
            return jsonify({'error': 'subsidiary_id is required'}), 400
        
        subsidiary = session.query(Subsidiary).get(subsidiary_id)
        if not subsidiary:
            return jsonify({'error': 'Subsidiary not found'}), 404
        
        # Check if link already exists
        existing = session.execute(
            select(account_subsidiary_links).where(
                (account_subsidiary_links.c.account_id == account_id) &
                (account_subsidiary_links.c.subsidiary_id == subsidiary_id)
            )
        ).first()
        
        if existing:
            return jsonify({'message': 'Subsidiary already linked', 'id': subsidiary_id}), 200
        
        # Create link
        session.execute(
            insert(account_subsidiary_links).values(
                account_id=account_id,
                subsidiary_id=subsidiary_id
            )
        )
        session.commit()
        
        return jsonify({
            'message': 'Subsidiary linked successfully',
            'account_id': account_id,
            'subsidiary_id': subsidiary_id
        }), 201
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/accounts/<int:account_id>/subsidiaries/<int:subsidiary_id>', methods=['DELETE'])
def unlink_account_subsidiary(account_id, subsidiary_id):
    """Unlink a subsidiary from an account"""
    session = get_session(engine)
    try:
        # Remove link from many-to-many table
        session.execute(
            delete(account_subsidiary_links).where(
                (account_subsidiary_links.c.account_id == account_id) &
                (account_subsidiary_links.c.subsidiary_id == subsidiary_id)
            )
        )
        session.commit()
        
        return jsonify({'message': 'Subsidiary unlinked successfully'}), 200
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 400
    finally:
        session.close()


@app.route('/api/subsidiaries/available', methods=['GET'])
def get_available_subsidiaries():
    """Get all subsidiaries (for linking)"""
    session = get_session(engine)
    try:
        account_id = request.args.get('account_id', type=int)
        subsidiaries = session.query(Subsidiary).filter(Subsidiary.is_active == True).all()
        
        result = []
        for sub in subsidiaries:
            # Check if already linked to this account
            is_linked = False
            if account_id:
            existing = session.execute(
                select(account_subsidiary_links).where(
                    (account_subsidiary_links.c.account_id == account_id) &
                    (account_subsidiary_links.c.subsidiary_id == sub.id)
                )
            ).first()
                is_linked = existing is not None
                # Also check if this is the primary account
                if not is_linked and sub.account_id == account_id:
                    is_linked = True
            
            result.append({
                'id': sub.id,
                'subcode': sub.subcode,
                'name': sub.name,
                'account_id': sub.account_id,
                'account_name': sub.account.name if sub.account else None,
                'account_code': sub.account.account_code if sub.account else None,
                'is_linked': is_linked
            })
        
        return jsonify(result)
    finally:
        session.close()


if __name__ == '__main__':
    import socket
    # Get local IP address
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)
    
    print("\n" + "="*50)
    print("  Accounting System Server Starting...")
    print("="*50)
    print(f"  Local access: http://localhost:5001")
    print(f"  Network access: http://{local_ip}:5001")
    print("="*50 + "\n")
    app.run(debug=True, port=5001, host='0.0.0.0')
