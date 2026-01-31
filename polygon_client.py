import requests
import datetime

def fetch_aggregates(ticker: str, start_time: datetime.datetime, end_time: datetime.datetime, multiplier: int, timespan: str, api_key: str):
    """
    Fetch stock aggregates from Polygon.io.
    
    Args:
        ticker: Stock ticker symbol (e.g., AAPL).
        start_time: Start datetime object (timezone aware preferred).
        end_time: End datetime object (timezone aware preferred).
        multiplier: The size of the timespan multiplier.
        timespan: The size of the time window (minute, hour, day, week, month, quarter, year).
        api_key: Polygon API Key.
        
    Returns:
        List of aggregates or raises Exception.
    """
    
    # Convert datetimes to Unix milliseconds
    start_ts = int(start_time.timestamp() * 1000)
    end_ts = int(end_time.timestamp() * 1000)
    
    url = f"https://api.polygon.io/v2/aggs/ticker/{ticker}/range/{multiplier}/{timespan}/{start_ts}/{end_ts}"
    
    params = {
        "adjusted": "true",
        "sort": "asc",
        "limit": 50000,
        "apiKey": api_key
    }
    
    response = requests.get(url, params=params)
    
    if response.status_code != 200:
        raise Exception(f"Polygon API Error: {response.status_code} - {response.text}")
        
    data = response.json()
    
    if "results" not in data:
        return []
        
    # Process results to be more friendly? Or just return as is.
    # Polygon returns: {v: volume, vw: vwap, o: open, c: close, h: high, l: low, t: timestamp, n: transactions}
    # We want Price (Close usually?) and Volume.
    # Let's return the raw results and let the main app or frontend parse it, 
    # but maybe add a human readable time.
    
    results = []
    for item in data["results"]:
        results.append({
            "timestamp": item["t"], # Unix MS
            "datetime": datetime.datetime.fromtimestamp(item["t"] / 1000, tz=datetime.timezone.utc).isoformat(),
            "price": item["c"], # Close price
            "high": item["h"],
            "low": item["l"],
            "volume": item["v"]
        })
        
    return results
