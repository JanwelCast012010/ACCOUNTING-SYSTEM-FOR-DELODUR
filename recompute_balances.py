#!/usr/bin/env python3
"""
One-off script: recompute all account balances from the postings table.
Use after fixing the balance logic (debit/credit by account type) so that
existing data matches the new convention.

Run from project root:
  python recompute_balances.py

Or trigger via API (with server running):
  POST /api/admin/recompute-balances
"""
import sys
import os

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import engine, recompute_all_account_balances
from models import get_session


def main():
    session = get_session(engine)
    try:
        result = recompute_all_account_balances(session)
        session.commit()
        print(f"Recomputed balances: {result['updated_count']} of {result['total_accounts']} accounts updated.")
        return 0
    except Exception as e:
        session.rollback()
        print(f"Error: {e}", file=sys.stderr)
        raise
    finally:
        session.close()


if __name__ == "__main__":
    sys.exit(main())
