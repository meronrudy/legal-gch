#!/bin/bash
set -euo pipefail

# Run script for FastAPI skeleton

echo "Starting FastAPI skeleton..."

# Set billing mode (default to stub for development)
export BILLING_MODE="${BILLING_MODE:-stub}"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the application
uvicorn main:app --reload --host 0.0.0.0 --port 8000