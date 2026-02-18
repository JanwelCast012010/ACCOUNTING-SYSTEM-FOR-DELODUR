# Simple Accounting System

A simple, web-based accounting system to track your personal finances. Clean UI, easy to use, no complex accounting jargon.

## Features

- ✅ **Account Management** - Create and manage accounts (Cash, Bank, Expenses, Income, etc.)
- ✅ **Transaction Recording** - Record transactions with automatic balance tracking
- ✅ **Dashboard** - View your financial overview at a glance
- ✅ **Double-Entry Validation** - System ensures all transactions balance correctly
- ✅ **Simple & Clean** - No accounting knowledge needed!

## Quick Start

### Windows Users (Easiest!)

**Just double-click `start-server.bat`** - it will:
- ✅ Check if Python is installed
- ✅ Install all dependencies automatically
- ✅ Start the server
- ✅ Open in your browser at `http://localhost:5001`

To stop the server, press `Ctrl+C` in the command window.

### Manual Setup (All Platforms)

#### 1. Install Dependencies

Make sure you have Python 3.7+ installed, then:

```bash
pip install -r requirements.txt
```

#### 2. Run the Application

```bash
python app.py
```

The server will start on `http://localhost:5001`

### 3. Open in Browser

Open your web browser and go to:
```
http://localhost:5001
```

## How to Use

### 1. Create Accounts

1. Click on the "Accounts" tab
2. Click "+ Add Account"
3. Enter account name (e.g., "Cash", "Bank Account", "Rent")
4. Select account type:
   - **Asset**: Things you own (Cash, Bank Account)
   - **Liability**: Things you owe (Credit Card, Loan)
   - **Income**: Money coming in (Salary, Sales)
   - **Expense**: Money going out (Rent, Groceries)
   - **Equity**: Your net worth

### 2. Record Transactions

1. Click on the "Transactions" tab
2. Click "+ Add Transaction"
3. Fill in:
   - **Date**: When the transaction occurred
   - **Description**: What happened (e.g., "Paid rent")
   - **Reference**: Optional (e.g., "Check #123")
   - **Postings**: At least 2 entries showing where money came from and went to

**Example Transaction:**
- Description: "Paid rent"
- Posting 1: Debit "Rent Expense" $1000
- Posting 2: Credit "Bank Account" $1000

The system automatically ensures debits equal credits!

### 3. View Dashboard

The dashboard shows:
- Total Assets
- Total Liabilities
- Net Worth (Assets - Liabilities)
- Total Income
- Total Expenses
- Profit/Loss (Income - Expenses)

## Understanding Transactions

**Simple Rule**: Every transaction must balance!

When you spend money:
- Money goes OUT of one account (e.g., Bank Account)
- Money goes INTO another account (e.g., Groceries Expense)

Example: "Bought groceries for $50"
- Bank Account: -$50 (money left)
- Groceries Expense: +$50 (expense recorded)
- Total: $0 ✅ (balanced!)

## Project Structure

```
accounting-system/
├── app.py              # Flask backend application
├── models.py           # Database models
├── requirements.txt    # Python dependencies
├── accounting.db       # SQLite database (created automatically)
├── templates/
│   └── index.html     # Main HTML page
└── static/
    ├── css/
    │   └── style.css  # Styles
    └── js/
        └── app.js     # Frontend JavaScript
```

## Technology Stack

- **Backend**: Python Flask (simple and powerful)
- **Database**: SQLite (no setup needed, just a file)
- **Frontend**: HTML, CSS, JavaScript (no frameworks, pure and simple)

## Requirements

- Python 3.7 or higher
- Flask 3.0.0
- SQLAlchemy 2.0.23

## Troubleshooting

**Port already in use?**
- Change the port in `app.py`: `app.run(debug=True, port=5001)`

**Database errors?**
- Delete `accounting.db` and restart the app (this will reset all data)

**Can't install dependencies?**
- Make sure you're using Python 3.7+
- Try: `pip3 install -r requirements.txt`

## License

This is a simple, open-source accounting system. Feel free to modify and use as needed.

## Future Enhancements

- Data export (CSV, JSON)
- Recurring transactions
- Budgeting features
- Multi-currency support
- User authentication

---

**Enjoy tracking your finances!** 💰
