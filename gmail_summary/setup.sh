#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "Creating virtual environment..."
python3 -m venv .venv

echo "Activating virtual environment..."
source .venv/bin/activate

echo "Installing dependencies..."
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt

echo ""
echo "Setup complete! Virtual environment is at: $SCRIPT_DIR/.venv"
echo ""
echo "Before running, make sure you have:"
echo "  1. credentials.json in this directory (from Google Cloud Console)"
echo "  2. ANTHROPIC_API_KEY set in your environment"
echo ""
echo "Run the script with:  bash run.sh"
echo "Schedule daily runs:  bash schedule.sh"
