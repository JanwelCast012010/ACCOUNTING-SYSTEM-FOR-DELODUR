"""
Test script to verify the DELODUR CORPORATION Accounting System
"""
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:5001"

def test_system():
    print("Testing DELODUR CORPORATION Accounting System...")
    print("=" * 50)
    
    # Test 1: Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/")
        print("[OK] Server is running")
    except:
        print("[ERROR] Server is not running")
        return
    
    # Test 2: Check accounts endpoint
    try:
        response = requests.get(f"{BASE_URL}/api/accounts")
        accounts = response.json()
        print(f"[OK] Accounts loaded: {len(accounts)} accounts")
    except Exception as e:
        print(f"[ERROR] Accounts endpoint failed: {e}")
        return
    
    # Test 3: Check dashboard endpoint
    try:
        response = requests.get(f"{BASE_URL}/api/dashboard")
        dashboard = response.json()
        print("[OK] Dashboard endpoint working")
    except Exception as e:
        print(f"[ERROR] Dashboard endpoint failed: {e}")
    
    # Test 4: Create a test journal entry
    try:
        test_entry = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "description": "Test Entry - System Verification",
            "payable_name": "Test Payable",
            "check_number": "TEST-001",
            "postings": [
                {
                    "account_id": 1,  # Should be Petty Cash Fund
                    "type": "debit",
                    "amount": 500.00,
                    "subsidiary": ""
                },
                {
                    "account_id": 2,  # Should be Cash in Bank
                    "type": "credit", 
                    "amount": 500.00,
                    "subsidiary": ""
                }
            ]
        }
        
        response = requests.post(f"{BASE_URL}/api/journal", 
                               json=test_entry,
                               headers={'Content-Type': 'application/json'})
        
        if response.status_code == 200:
            result = response.json()
            entry_id = result.get('id')
            print(f"[OK] Journal entry created: ID {entry_id}")
            
            # Test 5: Retrieve the created entry
            response = requests.get(f"{BASE_URL}/api/journal/{entry_id}")
            if response.status_code == 200:
                entry = response.json()
                print("[OK] Journal entry retrieved successfully")
                print(f"   Payable Name: {entry.get('payable_name', 'NOT SAVED')}")
                print(f"   Check Number: {entry.get('check_number', 'NOT SAVED')}")
                print(f"   Description: {entry.get('description', 'NOT SAVED')}")
                
                if entry.get('payable_name') == "Test Payable":
                    print("SUCCESS: VOUCHER FIELDS ARE SAVING CORRECTLY!")
                else:
                    print("ERROR: Voucher fields are not saving properly")
            else:
                print("[ERROR] Could not retrieve journal entry")
        else:
            print(f"[ERROR] Journal entry creation failed: {response.text}")
    except Exception as e:
        print(f"[ERROR] Journal entry test failed: {e}")
    
    print("=" * 50)
    print("Test completed!")

if __name__ == "__main__":
    test_system()
