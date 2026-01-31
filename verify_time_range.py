import requests
import datetime

# Configuration
BASE_URL = "http://127.0.0.1:8000"
TICKER = "AAPL"
# Use a known past valid timestamp (e.g., yesterday during trading hours)
# Let's use a recent date. If 2026 is future, the mock/user env might have specific data.
# The user's other files mentioned 2026 dates, so I'll stick to that or a reasonable recent date if I can infer it.
# The user's previous request mentioned "2026-01-13T20:44:00". I'll use that.
TARGET_TIME = "2026-01-13T20:44:00"

def test_custom_range():
    print(f"Testing custom range for {TICKER} at {TARGET_TIME}...")
    
    # Custom range: 30 mins before, 45 mins after
    payload = {
        "ticker": TICKER,
        "timestamp": TARGET_TIME,
        "interval": "1m",
        "before_minutes": 30,
        "after_minutes": 45
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/data", json=payload)
        response.raise_for_status()
        data = response.json()
        
        meta = data.get("meta", {})
        start_time_iso = meta.get("start_time")
        end_time_iso = meta.get("end_time")
        target_time_iso = meta.get("target_time")
        
        print(f"Meta Start: {start_time_iso}")
        print(f"Meta Target: {target_time_iso}")
        print(f"Meta End: {end_time_iso}")
        
        # Verify calculation
        target_dt = datetime.datetime.fromisoformat(target_time_iso)
        start_dt = datetime.datetime.fromisoformat(start_time_iso)
        end_dt = datetime.datetime.fromisoformat(end_time_iso)
        
        diff_start = (target_dt - start_dt).total_seconds() / 60
        diff_end = (end_dt - target_dt).total_seconds() / 60
        
        print(f"Calculated Before Minutes: {diff_start}")
        print(f"Calculated After Minutes: {diff_end}")
        
        if abs(diff_start - 30) < 0.1 and abs(diff_end - 45) < 0.1:
            print("SUCCESS: Time range calculated correctly.")
        else:
            print("FAILURE: Time range calculation mismatch.")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_custom_range()
