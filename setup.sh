#!/bin/bash

echo "Setting up Stock Dashboard..."
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 not found"
    exit 1
fi

echo "Python found: $(python3 --version)"

# Create venv if needed
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate
source venv/bin/activate

# Install
echo "Installing packages..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

# Verify
echo "Verifying installation..."
python -c "import fastapi, pandas, yfinance" 2>/dev/null

if [ $? -eq 0 ]; then
    echo ""
    echo "Setup complete!"
    echo ""
    echo "Run: python app.py"
    echo "Open: http://localhost:8000"
else
    echo "Error: Installation failed"
    exit 1
fi
