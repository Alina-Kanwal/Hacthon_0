#!/bin/bash
# ==============================================================================
# Digital FTE - Bronze Tier Runner
# ==============================================================================
# This script activates the virtual environment and starts the watcher.
#
# Usage:
#   ./run-bronze.sh
#
# Prerequisites:
#   - Virtual environment created (python -m venv venv)
#   - Dependencies installed (pip install watchdog openai python-dotenv requests)
#   - Ollama running (ollama serve)
#   - .env file configured (optional, for Gmail polling)
# ==============================================================================

set -e  # Exit on error

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# ==============================================================================
# CONFIGURATION
# ==============================================================================
VENV_DIR="venv"
WATCHER_SCRIPT="watcher.py"

# ==============================================================================
# FUNCTIONS
# ==============================================================================
print_header() {
    echo ""
    echo "============================================================"
    echo "  🤖 Digital FTE - Bronze Tier"
    echo "============================================================"
    echo ""
}

print_step() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

# ==============================================================================
# PRE-RUN CHECKS
# ==============================================================================
print_header

# Check if virtual environment exists
if [ ! -d "$VENV_DIR" ]; then
    print_error "Virtual environment not found!"
    echo "  Creating virtual environment..."
    python3 -m venv "$VENV_DIR"
    print_step "Virtual environment created"
fi

# Activate virtual environment
print_step "Activating virtual environment..."
source "$VENV_DIR/bin/activate"

# Check if required packages are installed
print_step "Checking dependencies..."
python -c "import watchdog" 2>/dev/null || {
    echo "  Installing missing packages..."
    pip install watchdog openai python-dotenv requests
}

# Check if Ollama is running
print_step "Checking Ollama..."
if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    print_warning "Ollama is not running!"
    echo "  Please start Ollama in another terminal:"
    echo "  $ ollama serve"
    echo ""
    read -p "Press Enter to continue anyway (watcher will fail without Ollama)..."
fi

# Check if .env exists
if [ -f ".env" ]; then
    print_step "Found .env configuration file"
else
    print_warning ".env file not found (optional)"
    echo "  Gmail polling will be disabled"
    echo "  Create .env from .env.example to enable email integration"
fi

# ==============================================================================
# START WATCHER
# ==============================================================================
echo ""
print_step "Starting Digital FTE Watcher..."
echo ""
echo "============================================================"
echo "  Monitor Logs: memory/Logs/"
echo "  Dashboard:    memory/Dashboard.md"
echo "  Stop:         Press Ctrl+C"
echo "============================================================"
echo ""

# Run the watcher
python "$WATCHER_SCRIPT"
