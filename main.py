from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import datetime
import os
from typing import Optional
from polygon_client import fetch_aggregates
from dotenv import load_dotenv
from zoneinfo import ZoneInfo

load_dotenv()

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Request Model
class StockRequest(BaseModel):
    ticker: str
    timestamp: str  # ISO 8601 format
    interval: str   # e.g., "1m", "5m", "1h"
    before_minutes: int = 60
    after_minutes: int = 10

@app.post("/api/data")
async def get_stock_data(request: StockRequest):
    api_key = os.getenv("POLYGON_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="API Key not configured")

    try:
        # Parse timestamp
        # Handling ISO format. Assuming user provides offset or we default to UTC if naive.
        # Given the user's prompt implies a specific point in time, likely their local time or UTC.
        # We'll try to parse as ISO.
        target_time = datetime.datetime.fromisoformat(request.timestamp)
        if target_time.tzinfo is None:
             # Assume Market Time (ET) for naive inputs from user
             target_time = target_time.replace(tzinfo=ZoneInfo("America/New_York"))
        
        # Calculate range based on user request
        start_time = target_time - datetime.timedelta(minutes=request.before_minutes)
        end_time = target_time + datetime.timedelta(minutes=request.after_minutes)
        
        # Parse interval
        # Simple parser: "5m" -> 5, "minute"
        multiplier = 1
        timespan = "minute"
        
        interval = request.interval.lower()
        if interval.endswith("m"):
            multiplier = int(interval[:-1])
            timespan = "minute"
        elif interval.endswith("h"):
            multiplier = int(interval[:-1])
            timespan = "hour"
        elif interval.endswith("d"):
            multiplier = int(interval[:-1])
            timespan = "day"
        
        # Calculate lookback period for average volume (30 days to ensure 14 trading days)
        lookback_days = 30
        lookback_start_time = start_time - datetime.timedelta(days=lookback_days)
        
        full_data = fetch_aggregates(
            ticker=request.ticker.upper(),
            start_time=lookback_start_time,
            end_time=end_time,
            multiplier=multiplier,
            timespan=timespan,
            api_key=api_key
        )
        
        # Filter for the requested range
        result_data = []
        
        # Helper to get time of day (minutes from midnight)
        def get_minutes_from_midnight(dt):
            return dt.hour * 60 + dt.minute

        # Create a map for Previous Close lookup (for ATR)
        # Assumes full_data is sorted by time (Polygon default, but let's be sure)
        full_data.sort(key=lambda x: x["timestamp"])
        prev_close_map = {}
        for i in range(1, len(full_data)):
            # Map current timestamp -> previous item's close
            prev_close_map[full_data[i]["timestamp"]] = full_data[i-1]["price"]
            
        for item in full_data:
            item_dt = datetime.datetime.fromisoformat(item["datetime"])
            
            # Check if this item is within our requested display range
            if start_time <= item_dt <= end_time:
                # Calculate Average Volume for this time of day over the last 14 TRADING days
                target_minutes = get_minutes_from_midnight(item_dt)
                
                # Find all matching historical items
                matching_items = []
                for historical_item in full_data:
                    h_dt = datetime.datetime.fromisoformat(historical_item["datetime"])
                    
                    # Strictly past date
                    if h_dt.date() < item_dt.date():
                        # Check if it's the same time of day
                        if get_minutes_from_midnight(h_dt) == target_minutes:
                             matching_items.append(historical_item)
                
                # Sort by date descending (newest first)
                matching_items.sort(key=lambda x: x["datetime"], reverse=True)
                
                # Take top 14
                recent_14_items = matching_items[:14]
                volumes = [x["volume"] for x in recent_14_items]
                
                # Calculate True Range for these 14 items
                
                # ATR Logic Update: User wants "Last 14 candles", not "Last 14 days same time".
                # The 'item' is the current candle.
                # We need the current candle + previous 13 candles from the sequential full_data calculation.
                
                # finding index of 'item' in 'full_data'. 
                # Since we iterate 'full_data', we can track index or find it.
                # Since 'full_data' is sorted and we are iterating 'item' from it... 
                # Wait, the outer loop iterates 'item in full_data'.
                # But we don't have the index 'i' in the loop: "for item in full_data:"
                # Let's verify loop structure.
                # Lines 90+: "for item in full_data:"
                # We should change loop to "for i, item in enumerate(full_data):" to get index efficiently.
                
                # I will assume I can't change the loop line in this 'replace_file_content' block easily without context?
                # Actually I can't see the loop definition line in this block (starts 111).
                # But I can find the index easily since full_data is sorted by timestamp.
                # Or I can just loop with enumerate in a wider edit? No, I am restricted to this block.
                # I'll use the timestamp to find index? Map lookup?
                # I already built a map? No, I built prev_close_map.
                
                # Let's assume binary search or just index lookup.
                # Or better: `full_data` is a list. `try: idx = full_data.index(item)`? 
                # `item` is the dictionary object from the list. Identity match works.
                curr_idx = -1
                # Try identity match (fastest) - assumes 'item' is exact object from list
                try:
                    curr_idx = full_data.index(item)
                except ValueError:
                    pass
                
                atr_ranges = []
                if curr_idx != -1 and curr_idx >= 13:
                     # Get slice of 14 candles: [i-13, ... i]
                     # Indices: i-13, i-12 ... i. length = 14.
                     candle_slice = full_data[curr_idx-13 : curr_idx+1]
                     
                     for candle in candle_slice:
                        h = candle["high"]
                        l = candle["low"]
                        # prev_close lookup
                        prev_close = prev_close_map.get(candle["timestamp"])
                        
                        tr = h - l
                        if prev_close is not None:
                             tr = max(h - l, abs(h - prev_close), abs(l - prev_close))
                        atr_ranges.append(tr)
                
                ranges = atr_ranges # For history display

                if volumes:
                    # Average Volume (Remains Seasonal / Same Time)
                    avg_vol = sum(volumes) / len(volumes)
                    item["average_volume"] = avg_vol
                    item["volume_history"] = volumes 
                    
                    # Average ATR (Sequential 14 candles)
                    if ranges:
                        avg_atr = sum(ranges) / len(ranges)
                        item["average_atr"] = avg_atr
                        item["atr_history"] = ranges
                    else:
                        item["average_atr"] = 0
                        item["atr_history"] = []

                else:
                    item["average_volume"] = 0
                    item["volume_history"] = []
                    item["average_atr"] = 0
                    item["atr_history"] = []
                
                # Accumulated Volume (from start of day)
                # Sum of all volumes in full_data for the same date up to current item time.
                # Optimization: We can just loop backwards or filter. 
                # Since full_data is sorted, we can use that.
                
                # Naive approach (performance fine for typical 1m intervals for 30 days ~ 10-20k items, filtered per item):
                # Filter full_data for: 
                # 1. Same Date (item_dt.date())
                # 2. Timestamp <= item["timestamp"]
                # Warning: item_dt is from ISO format string. historical_item has 'datetime' string too.
                # Comparing dates:
                
                acc_vol = 0
                target_date = item_dt.date()
                target_ts = item["timestamp"]
                
                # We can refine the search logic since full_data is sorted.
                # But simple iteration is safest against edge cases.
                # We can iterate full_data.
                # To speed up: Only look at the same day. 
                
                # Actually, since 'curr_idx' (found above) is the index of 'item',
                # we can just walk BACKWARDS from curr_idx until the date changes.
                if curr_idx != -1:
                    j = curr_idx
                    while j >= 0:
                        hist_item = full_data[j]
                        # Check date change
                        # Need datetime object for hist_item
                        h_dt_obj = datetime.datetime.fromisoformat(hist_item["datetime"])
                        if h_dt_obj.date() != target_date:
                            break
                        
                        acc_vol += hist_item["volume"]
                        j -= 1
                
                item["accumulated_volume"] = acc_vol
                
                # Add formatted Market Time strings for frontend
                # item_dt is UTC (from Polygon timestamp). Convert to NY.
                ny_dt = item_dt.astimezone(ZoneInfo("America/New_York"))
                item["market_time"] = ny_dt.strftime("%I:%M %p") # 09:18 AM
                item["market_datetime"] = ny_dt.isoformat() 
                
                result_data.append(item)
        
        return {
            "meta": {
                "ticker": request.ticker,
                # Format target/start/end times as simple strings for display
                "target_time_display": target_time.astimezone(ZoneInfo("America/New_York")).strftime("%I:%M %p"),
                "start_time_display": start_time.astimezone(ZoneInfo("America/New_York")).strftime("%I:%M %p"),
                "end_time_display": end_time.astimezone(ZoneInfo("America/New_York")).strftime("%I:%M %p"),
                
                "target_time": target_time.isoformat(),
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "interval": request.interval
            },
            "data": result_data
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid timestamp format or value: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching data: {str(e)}")

# Mount static files (Frontend)
app.mount("/", StaticFiles(directory="static", html=True), name="static")
# Actually, let's create the static dir first in the next step, but for now I'll include it and ensure the dir is created.
