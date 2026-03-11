#!/bin/bash
set -e

echo "=== Initializing Vigilante_Storage ==="

# Check if virtualenv exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtualenv
echo "Activating virtual environment..."
source venv/bin/activate

# Install requirements
echo "Installing dependencies..."
pip install -r requirements.txt

# Create .env from .env.example if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating default .env file..."
    cp .env.example .env
    echo "Please configure your .env file with correct MySQL credentials before running!"
    exit 1
fi

# Ensure storage directory exists
mkdir -p storage_data

echo "=== Starting Vigilante_Storage Server ==="
python -m src.main
