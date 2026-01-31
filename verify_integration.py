import datetime
import os
from polygon_client import fetch_aggregates

# Set the key for testing
api_key = "rTBoIHtUetcWO0qOMEES1G0usZuMBi_P"

def test_fetch():
    print("Testing Polygon API connection...")
    try:
        # Test with AAPL, yesterday (or a known trading day)
        # 2026-01-13 is a Tuesday. Let's try 2026-01-12 (Monday)
        ticker = "AAPL"
        target = datetime.datetime(2026, 1, 12, 10, 0, 0, tzinfo=datetime.timezone.utc)
        start = target - datetime.timedelta(hours=1)
        end = target + datetime.timedelta(minutes=10)
        
        print(f"Fetching {ticker} from {start} to {end}...")
        results = fetch_aggregates(ticker, start, end, 1, "minute", api_key)
        
        print(f"Success! Received {len(results)} data points.")
        if results:
            print("First point:", results[0])
            print("Last point:", results[-1])
        else:
            print("Warning: No data returned (market might be closed or free tier limit).")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_fetch()
