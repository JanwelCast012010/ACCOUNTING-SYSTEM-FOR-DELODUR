# Resume Bullets - Accounting System Project

## Project Description (Short Version)
**Full-Stack Double-Entry Accounting System** - Web-based accounting application with multi-company support, accounts receivable/payable, financial reporting, and audit trail capabilities.

---

## How the System Works (Technical Overview)

• **Architecture**: Built a three-tier web application (Frontend → Flask API → MySQL Database) with Redis caching layer for improved performance

• **Double-Entry Bookkeeping Engine**: Implemented accounting validation logic ensuring all transactions maintain balanced debits and credits across multiple accounts with real-time balance updates

• **Multi-Company Support**: Designed data isolation architecture allowing users to manage separate accounting books for multiple companies with company-specific accounts, transactions, and customers

• **RESTful API**: Developed comprehensive REST API endpoints using Flask for CRUD operations on accounts, transactions, customers, suppliers, invoices, and bills with JSON-based communication

• **Authentication & Security**: Implemented session-based authentication with bcrypt password hashing, role-based access control (Manager/Accounting roles), and input validation to prevent SQL injection and XSS attacks

• **Accounts Receivable/Payable Modules**: Built complete AR/AP workflows including invoice/bill creation, payment tracking, aging reports, and customer/supplier balance management

• **Financial Reporting**: Created dashboard analytics, trial balance, income statement, and balance sheet reports with real-time data aggregation from transaction postings

• **Database Design**: Designed and implemented complex relational database schema with SQLAlchemy ORM, including hierarchical account structures, transaction-postings relationships, and audit logging

• **Data Import/Export**: Integrated Excel file processing using Pandas and OpenPyXL for bulk data import/export functionality and template-based data entry

• **Production Deployment**: Containerized application using Docker and Docker Compose with Gunicorn WSGI server, Nginx reverse proxy, automated backups, and health monitoring

• **Period Management & Audit Trail**: Implemented period closing functionality to lock historical transactions and comprehensive audit logging system tracking all user actions and data changes

---

## Technologies & Skills for Resume

### Programming Languages
• **Python 3.11** | **JavaScript (ES6+)** | **SQL**

### Frameworks & Libraries
• **Flask** | **SQLAlchemy** | **Pandas** | **OpenPyXL**

### Databases
• **MySQL 8.0** | **SQLite** | **Redis**

### Frontend
• **HTML5** | **CSS3** | **Vanilla JavaScript**

### DevOps & Deployment
• **Docker** | **Docker Compose** | **Gunicorn** | **Nginx** | **Gevent**

### Security & Authentication
• **bcrypt** | **Flask-Limiter** | **Session Management**

### Testing & Monitoring
• **pytest** | **psutil** | **APScheduler**

### Key Concepts
• RESTful API Design | Database Migration | Multi-tenancy Architecture | Business Logic Implementation

---

## One-Line Resume Entry

**Full-Stack Accounting System** - Developed web-based double-entry accounting application using Python/Flask, MySQL, and JavaScript with multi-company support, AR/AP modules, financial reporting, and Docker deployment


