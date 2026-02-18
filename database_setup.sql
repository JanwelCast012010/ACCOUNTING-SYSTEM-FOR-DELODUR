-- DELODUR CORPORATION ACCOUNTING SYSTEM DATABASE
-- Run this script in MySQL Workbench to create the database

-- Create the database
CREATE DATABASE IF NOT EXISTS delodur_accounting 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

-- Use the database
USE delodur_accounting;

-- Create accounts table
CREATE TABLE accounts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    account_code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL,
    type ENUM('Asset', 'Liability', 'Equity', 'Income', 'Expense') NOT NULL,
    parent_id INT NULL,
    balance DECIMAL(15,2) DEFAULT 0.00,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (parent_id) REFERENCES accounts(id) ON DELETE SET NULL,
    INDEX idx_account_code (account_code),
    INDEX idx_account_type (type)
);

-- Create customers table
CREATE TABLE customers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(50),
    address TEXT,
    credit_limit DECIMAL(15,2) DEFAULT 0.00,
    balance DECIMAL(15,2) DEFAULT 0.00,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_customer_name (name)
);

-- Create transactions table (enhanced with voucher fields)
CREATE TABLE transactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    date DATE NOT NULL,
    description TEXT NOT NULL,
    reference VARCHAR(100),
    transaction_type ENUM('Journal', 'Sale', 'Purchase', 'Payment', 'Receipt') DEFAULT 'Journal',
    
    -- Voucher specific fields
    payable_name VARCHAR(255),
    check_number VARCHAR(50),
    amount_in_words TEXT,
    figures DECIMAL(15,2),
    
    created_by VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_transaction_date (date),
    INDEX idx_transaction_type (transaction_type),
    INDEX idx_check_number (check_number)
);

-- Create postings table (enhanced with subsidiary field)
CREATE TABLE postings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    transaction_id INT NOT NULL,
    debit_account_id INT NULL,
    credit_account_id INT NULL,
    amount DECIMAL(15,2) NOT NULL,
    subsidiary VARCHAR(255),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE CASCADE,
    FOREIGN KEY (debit_account_id) REFERENCES accounts(id) ON DELETE RESTRICT,
    FOREIGN KEY (credit_account_id) REFERENCES accounts(id) ON DELETE RESTRICT,
    
    INDEX idx_transaction_id (transaction_id),
    INDEX idx_debit_account (debit_account_id),
    INDEX idx_credit_account (credit_account_id)
);

-- Insert default chart of accounts
INSERT INTO accounts (account_code, name, type) VALUES
-- Assets
('10001', 'Petty Cash Fund', 'Asset'),
('10002', 'Cash in Bank - BPI', 'Asset'),
('10003', 'Cash in Bank - BDO', 'Asset'),
('10101', 'Accounts Receivable - Trade', 'Asset'),
('10102', 'Advances to Employees', 'Asset'),
('10103', 'Advances to Officers', 'Asset'),
('10201', 'Inventory - Raw Materials', 'Asset'),
('10202', 'Inventory - Finished Goods', 'Asset'),
('10301', 'Office Equipment', 'Asset'),
('10302', 'Accumulated Depreciation - Office Equipment', 'Asset'),

-- Liabilities
('20001', 'Accounts Payable - Trade', 'Liability'),
('20002', 'Accrued Expenses', 'Liability'),
('20003', 'Notes Payable', 'Liability'),
('20101', 'SSS Payable', 'Liability'),
('20102', 'PhilHealth Payable', 'Liability'),
('20103', 'Pag-IBIG Payable', 'Liability'),
('20104', 'Withholding Tax Payable', 'Liability'),

-- Equity
('30001', 'Capital Stock', 'Equity'),
('30002', 'Retained Earnings', 'Equity'),
('30003', 'Current Year Earnings', 'Equity'),

-- Income
('40001', 'Sales Revenue', 'Income'),
('40002', 'Service Revenue', 'Income'),
('40003', 'Interest Income', 'Income'),
('40004', 'Other Income', 'Income'),

-- Expenses
('50001', 'Office Supplies Expense', 'Expense'),
('50002', 'Utilities Expense', 'Expense'),
('50003', 'Rent Expense', 'Expense'),
('50004', 'Salaries and Wages', 'Expense'),
('50005', 'Professional Fees', 'Expense'),
('50006', 'Transportation Expense', 'Expense'),
('50007', 'Communication Expense', 'Expense'),
('50008', 'Depreciation Expense', 'Expense'),
('50009', 'Interest Expense', 'Expense'),
('50010', 'Miscellaneous Expense', 'Expense');

-- Create a user for the application (optional, for security)
-- CREATE USER 'delodur_user'@'localhost' IDENTIFIED BY 'delodur_password123';
-- GRANT ALL PRIVILEGES ON delodur_accounting.* TO 'delodur_user'@'localhost';
-- FLUSH PRIVILEGES;

-- Display success message
SELECT 'Database setup completed successfully!' as Status;
SELECT COUNT(*) as 'Accounts Created' FROM accounts;
