#!/bin/bash

# Activate virtual environment
source venv/bin/activate

# Export API Key (User provided)
export POLYGON_API_KEY="rTBoIHtUetcWO0qOMEES1G0usZuMBi_P"

# Run the application
echo "Starting Stock Analyzer..."
echo "Open http://127.0.0.1:8000 in your browser"
uvicorn main:app --reload
