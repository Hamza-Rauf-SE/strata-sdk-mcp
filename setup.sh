#!/bin/bash

# Strata Docs MCP Server Setup Script
# This script sets up the virtual environment, installs dependencies, and starts the server

set -e  # Exit on any error

# Set GitHub token for authenticated access to private repositories
export GH_TOKEN="Enter your GitHub token here which have navapbc organization Access to the private repositories"

echo "🚀 Setting up Strata Docs MCP Server"
echo "=================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 is not installed. Please install Python 3 and try again."
    exit 1
fi

print_status "Python 3 found: $(python3 --version)"

# Check if we're in the right directory
if [ ! -f "main.py" ] || [ ! -f "requirements.txt" ]; then
    print_error "Please run this script from the project root directory (where main.py and requirements.txt are located)"
    exit 1
fi

print_status "Project files found"

# Create virtual environment
echo ""
print_info "Creating Python virtual environment..."
if [ -d "venv" ]; then
    print_warning "Virtual environment 'venv' already exists. Removing it..."
    rm -rf venv
fi

python3 -m venv venv
print_status "Virtual environment created"

# Activate virtual environment
echo ""
print_info "Activating virtual environment..."
source venv/bin/activate
print_status "Virtual environment activated"

# Upgrade pip
echo ""
print_info "Upgrading pip..."
pip install --upgrade pip
print_status "Pip upgraded"

# Install dependencies
echo ""
print_info "Installing dependencies from requirements.txt..."
pip install -r requirements.txt
print_status "Dependencies installed"

# Check if .env file exists, if not create from example
echo ""
if [ ! -f ".env" ]; then
    if [ -f "env.example" ]; then
        print_info "Creating .env file from env.example..."
        cp env.example .env
        print_status ".env file created"
        print_warning "Please review and modify .env file if needed"
    else
        print_warning "No .env file found. Using default configuration."
    fi
else
    print_status ".env file already exists"
fi

# Test the installation
echo ""
print_info "Testing the installation..."
python -c "import strata_docs_mcp; print('Module imports successfully')" 2>/dev/null || {
    print_error "Module import test failed"
    exit 1
}
print_status "Installation test passed"

# Start the server
echo ""
print_info "Starting Strata Docs MCP Server..."
echo ""
print_info "Server will be available at: http://localhost:8000"
print_info "MCP endpoint: http://localhost:8000/mcp"
print_info "Health check: http://localhost:8000/health"
print_info "Press Ctrl+C to stop the server"
echo ""

# Start the server
python main.py
