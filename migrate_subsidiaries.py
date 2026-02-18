"""
Migrate subsidiaries from localStorage to MySQL database
"""
import requests
import json

BASE_URL = "http://localhost:5001"

def migrate_subsidiaries():
    print("Migrating subsidiaries from localStorage to MySQL...")
    
    # The data you showed in the frontend: "10103 | Advances to Officers | TEST"
    # Let's add this to MySQL
    
    try:
        # First, get the account ID for account code 10103
        response = requests.get(f"{BASE_URL}/api/accounts")
        accounts = response.json()
        
        account_10103 = None
        for account in accounts:
            if account['account_code'] == '10103':
                account_10103 = account
                break
        
        if not account_10103:
            print("Account 10103 not found!")
            return
        
        print(f"Found account: {account_10103['account_code']} - {account_10103['name']}")
        
        # Add the subsidiary "TEST" for account 10103
        subsidiary_data = {
            "account_id": account_10103['id'],
            "subcode": "10103",
            "name": "TEST"
        }
        
        response = requests.post(f"{BASE_URL}/api/subsidiaries", 
                               json=subsidiary_data,
                               headers={'Content-Type': 'application/json'})
        
        if response.status_code == 200:
            print("SUCCESS: Successfully migrated subsidiary: 10103 - TEST")
        else:
            print(f"ERROR: Error migrating subsidiary: {response.text}")
        
        # Verify the migration
        response = requests.get(f"{BASE_URL}/api/subsidiaries")
        subsidiaries = response.json()
        
        print(f"\nSubsidiaries in MySQL database: {len(subsidiaries)}")
        for sub in subsidiaries:
            print(f"  - {sub['subcode']}: {sub['name']} ({sub['account_name']})")
        
    except Exception as e:
        print(f"Error during migration: {e}")

if __name__ == "__main__":
    migrate_subsidiaries()
