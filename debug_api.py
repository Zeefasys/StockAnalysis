import requests
import json
import datetime

url = "http://localhost:8000/api/data"
payload = {
    "ticker": "AAPL",
    # Using a naive timestamp as the frontend would send
    "timestamp": "2026-01-14T09:18:00", 
    "interval": "1m",
    "before_minutes": 5,
    "after_minutes": 5
}

print(f"Sending payload: {json.dumps(payload, indent=2)}")

try:
    response = requests.post(url, json=payload)
    response.raise_for_status()
    data = response.json()
    
    print("\n--- Meta ---")
    print(json.dumps(data.get("meta"), indent=2))
    
    print("\n--- First 3 Rows ---")
    for row in data.get("data", [])[:3]:
        print(f"Timestamp: {row['timestamp']}, Datetime: {row['datetime']}, Price: {row['price']}")
        
    print("\n--- Target Time Matching (?) ---")
    # Check if we can find the target time in the rows
    target_found = False
    for row in data.get("data", []):
        if "09:18" in row["datetime"] or "14:18" in row["datetime"]: # UTC 14:18 is ET 09:18
             print(f"FOUND MATCH: {row}")
             target_found = True
    
    if not target_found:
        print("WARNING: Exact target time 09:18 ET (14:18 UTC) not found in response data.")

except Exception as e:
    print(f"Error: {e}")
    if hasattr(e, 'response') and e.response:
        print(e.response.text)
