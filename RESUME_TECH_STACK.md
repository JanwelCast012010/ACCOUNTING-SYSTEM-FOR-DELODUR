# Accounting System - Resume Documentation

## How the System Works

### System Architecture
- **Web-based double-entry accounting system** with multi-company support, allowing users to manage separate accounting books for multiple companies
- **Three-tier architecture**: Web interface (browser), Flask application server, and MySQL database with optional Redis caching layer
- **RESTful API design** with JSON-based communication between frontend and backend for all data operations
- **Session-based authentication** with role-based access control (Manager, Accounting roles) and secure password hashing using bcrypt
- **Real-time balance computation** - account balances are automatically updated when transactions are posted, with validation ensuring debits equal credits

### Core Functionality
- **Double-entry bookkeeping engine** that enforces accounting rules - every transaction must have balanced debits and credits across multiple accounts
- **Chart of Accounts management** with hierarchical account structure (parent-child relationships), account codes, and categorization by type (Asset, Liability, Equity, Income, Expense)
- **Transaction management** supporting multiple document types: Check Vouchers (CV), Official Receipts (OR), Journal Vouchers (JV), Sales Invoices (SI), and Purchase Invoices
- **Accounts Receivable (AR) module** - customer management, invoice creation and tracking, payment recording, aging reports, and customer balance tracking
- **Accounts Payable (AP) module** - supplier management, bill recording, payment tracking, and vendor balance management
- **Books of Accounts** - organized views of general ledger by document type for compliance and regulatory reporting requirements
- **Financial reporting** including dashboard analytics, trial balance, income statement, balance sheet, and account ledger views
- **Period management** with period closing functionality to lock historical transactions and maintain audit integrity
- **Audit trail system** that logs all user actions, data changes, and system events with timestamps and user identification

### Data Management & Security
- **Multi-company data isolation** - accounts, transactions, customers, and suppliers are segregated by company with user-selectable active company context
- **Input validation and sanitization** - all user inputs are validated server-side to prevent SQL injection, XSS attacks, and data corruption
- **Automated backup system** with scheduled database backups (mysqldump), file archiving, and configurable retention policies
- **Database migration scripts** for schema updates, data migrations, and adding new features without data loss
- **Balance recomputation utilities** to verify and correct account balances from transaction postings when needed

### Deployment & Operations
- **Docker containerization** with multi-service Docker Compose setup including application, MySQL, Redis, Nginx reverse proxy, and backup services
- **Production-ready deployment** using Gunicorn WSGI server with gevent workers for high concurrency and performance
- **Nginx reverse proxy** for load balancing, SSL termination, and static file serving
- **Health monitoring** with health check endpoints, system monitoring scripts, and logging infrastructure
- **Environment-based configuration** supporting development, production, and testing environments with separate database connections

---

## Technologies & Programming Languages for Resume

### Programming Languages
- **Python 3.11** - Primary backend language for application logic, data processing, and business rules
- **JavaScript (ES6+)** - Frontend interactivity, DOM manipulation, API communication, and client-side validation
- **SQL** - Database queries, stored procedures, and database schema design

### Web Frameworks & Libraries
- **Flask 2.3.3/3.0.0** - Python web framework for RESTful API endpoints, request handling, and session management
- **SQLAlchemy 2.0.23** - Python ORM for database abstraction, relationship mapping, and query building
- **Werkzeug 2.3.7/3.0.1** - WSGI utilities, security features, and request/response handling

### Databases
- **MySQL 8.0** - Production relational database for persistent data storage with ACID compliance
- **SQLite** - Development database for local testing and rapid prototyping
- **Redis 7** - In-memory data store for session management, caching, and performance optimization

### Frontend Technologies
- **HTML5** - Semantic markup and structure
- **CSS3** - Styling, responsive design, and modern UI components
- **Vanilla JavaScript** - No framework dependencies, pure JavaScript for maintainability

### Data Processing & File Handling
- **Pandas 2.1.4** - Data manipulation, analysis, and Excel file processing
- **OpenPyXL 3.1.2** - Excel file reading and writing for data import/export functionality
- **xlrd 2.0.1** - Legacy Excel file format support

### Security & Authentication
- **bcrypt 4.0.1** - Password hashing and secure credential storage
- **Flask-Limiter 3.5.0** - Rate limiting for API endpoints and login protection
- **python-dotenv 1.0.0** - Environment variable management for secure configuration

### Production & Deployment
- **Docker** - Containerization for consistent deployment across environments
- **Docker Compose** - Multi-container orchestration and service management
- **Gunicorn 21.2.0** - Production WSGI HTTP server with gevent worker class
- **Nginx** - Reverse proxy, load balancing, and static file serving
- **Gevent 23.9.1** - Asynchronous networking library for high-concurrency request handling

### Development & Testing Tools
- **pytest 7.4.3** - Python testing framework for unit and integration tests
- **pytest-flask 1.3.0** - Flask-specific testing utilities
- **coverage 7.3.2** - Code coverage analysis

### Monitoring & Maintenance
- **psutil 5.9.6** - System and process monitoring utilities
- **APScheduler 3.10.4** - Task scheduling for automated backups and maintenance jobs

### Additional Tools & Concepts
- **RESTful API Design** - REST principles for API architecture
- **Database Migration** - Schema versioning and data migration strategies
- **Session Management** - Server-side session handling and security
- **File Upload Handling** - Secure file upload with validation and storage
- **Excel Import/Export** - Business data integration via spreadsheet formats
- **Multi-tenancy Architecture** - Data isolation and company-based access control

---

## Key Skills Demonstrated

- **Full-Stack Development** - End-to-end web application development from database to UI
- **Database Design** - Complex relational database schema with foreign keys, indexes, and relationships
- **API Development** - RESTful API design and implementation with proper error handling
- **Security Best Practices** - Authentication, authorization, input validation, and secure password storage
- **DevOps & Deployment** - Docker containerization, production server configuration, and deployment automation
- **Business Logic Implementation** - Complex accounting rules, double-entry validation, and financial calculations
- **Data Processing** - Excel file handling, data import/export, and bulk operations
- **System Architecture** - Multi-tier application design, separation of concerns, and scalable architecture


