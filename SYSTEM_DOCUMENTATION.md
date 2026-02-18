# System Documentation
## Accounting Suite

---

### 1. Purpose

This document describes the Accounting Suite: a web-based accounting system for one or more companies. It is intended for persons who operate, maintain, or review the system.

The system supports:
- Recording transactions using double-entry bookkeeping
- Managing the chart of accounts and customers (payors/payees)
- Maintaining books of accounts (disbursement, receipts, purchases, journal, sales)
- Basic financial reporting and administrative tasks

---

### 2. Main Concepts

**Double-entry:** Each transaction has one or more lines (postings). Each line has a debit account and a credit account. Total debits must equal total credits.

**Chart of accounts:** A list of accounts (e.g. Asset, Liability, Equity, Income, Expense), each with a code. Transactions are classified using these accounts.

**Books of accounts:** Views of the general ledger by document type (e.g. Check Voucher, Official Receipt, Journal Voucher, Sales Invoice) for compliance and reporting.

**Multi-company:** The system can hold data for more than one company. The user selects the active company; accounts, transactions, and customers are kept separate per company.

---

### 3. System Overview

The system has three main parts:

1. **Interface** — A web interface (browser). Users log in and work through menus and forms. Data is loaded and saved via requests to the server.

2. **Application** — A server application (Flask, Python). It handles login, permissions, and all business rules. It talks to the database and sends data to the interface.

3. **Database** — A MySQL database. It stores companies, accounts, transactions, postings, customers, and users.

Additional parts include configuration (e.g. development vs production), security checks, backup, and monitoring.

**Technologies in use:** Python, Flask, SQLAlchemy, MySQL, HTML/CSS/JavaScript. Optional: Docker, Nginx, Gunicorn.

---

### 4. Data Stored

- **Companies** — Name, address, tax identification, and related details.
- **Accounts** — Account code, name, type (Asset, Liability, Equity, Income, Expense), balance, and link to company.
- **Transactions** — Date, description, reference, document type, voucher details (e.g. payee, check number, amount in words). Each transaction belongs to one company.
- **Postings** — The lines of each transaction: debit account, credit account, amount, and optional subsidiary (e.g. customer name).
- **Customers** — Code, name, tax ID, contact and address, per company.
- **Users** — Login name, password (stored hashed), full name, role (e.g. Manager, Accounting), and related fields.

Account balances are stored on the account record. They can be recalculated from postings when needed (recompute script or admin function).

Document types (e.g. CV, OR, JV, SI) identify the kind of voucher and are used to filter the books of accounts.

---

### 5. Security and Configuration

- **Login:** Users sign in with username and password. The session stores user identity and role. Some actions are restricted by role (e.g. only Manager can perform certain administrative tasks).
- **Input:** Data entered by users is validated and sanitized. Requests are checked for size and type where appropriate.
- **Headers and limits:** The application can send security-related headers and apply rate limits (e.g. on login attempts).
- **Configuration:** Settings (database connection, session duration, backup schedule, etc.) are read from configuration or environment. Different sets exist for development, production, and testing.

Security-relevant events can be written to logs for review.

---

### 6. Backup and Restore

- **Database:** The database can be backed up (e.g. using mysqldump). Backups can be compressed and stored with a timestamp.
- **Files:** Application and upload files can be archived separately.
- **Logs:** Log files can be included in backup procedures.
- **Retention:** How long backups are kept is configurable.
- **Restore:** The database can be restored from a backup file when required.

Backups can be run on a schedule (e.g. daily) or manually. See the backup script and production guide for commands and options.

---

### 7. Maintenance and Scripts

Common maintenance tasks and scripts include:

- **check_and_add_customer_code.py** — Ensures the customers table has a code column (and index if needed).
- **migrate_*.py** — Scripts that add or fill in columns (e.g. customer code, TIN) or move data (e.g. from subsidiaries to customers).
- **recompute_balances.py** — Recomputes account balances from postings (for the legacy SQLite path; similar logic may be available for MySQL).
- **backup_system.py** — Run backup, restore, list backups, or check status.

The application’s database initialization (init_db) can create tables and apply schema updates (e.g. new columns, indexes, default data) when the system is set up or upgraded.

---

### 8. Summary

The Accounting Suite is a web-based double-entry accounting system. It supports multiple companies, a chart of accounts, customers, and books of accounts. It uses Flask and MySQL, with session-based login and role-based access. Data is organized by company. Transactions are stored as headers and lines (postings), with document type and voucher information for compliance. Backup, monitoring, and deployment options are described in the production guide and related scripts.

---

*End of System Documentation*
