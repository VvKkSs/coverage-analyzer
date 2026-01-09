#!/bin/bash

# Coverage Analyzer - Setup Script
echo "========================================="
echo "Coverage Analyzer Setup"
echo "========================================="

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.9"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "Error: Python 3.9+ required. Found: $python_version"
    exit 1
fi
echo "✓ Python $python_version found"

# Create virtual environment
echo ""
echo "Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate
echo "✓ Virtual environment created"

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo "✓ Dependencies installed"

# Create directories
echo ""
echo "Creating project directories..."
mkdir -p examples output .cache logs
echo "✓ Directories created"

# Create .env template if it doesn't exist
if [ ! -f .env ]; then
    echo ""
    echo "Creating .env template..."
    cat > .env << 'EOF'
# Coverage Analyzer Configuration
# Uncomment and set your API key

# For Anthropic Claude
# ANTHROPIC_API_KEY=your-anthropic-api-key-here

# For OpenAI
# OPENAI_API_KEY=your-openai-api-key-here

# For Ollama (local, no key needed)
# Just install Ollama from https://ollama.ai
EOF
    echo "✓ .env template created"
    echo ""
    echo "⚠️  IMPORTANT: Edit .env file and add your API key"
fi

# Create src/__init__.py
mkdir -p src
touch src/__init__.py

# Check if sample coverage report exists
if [ ! -f examples/sample_coverage.txt ]; then
    echo ""
    echo "⚠️  Sample coverage report not found in examples/"
    echo "Please add your coverage report to examples/sample_coverage.txt"
fi

echo ""
echo "========================================="
echo "Setup Complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo "1. Activate virtual environment:"
echo "   source venv/bin/activate"
echo ""
echo "2. Set your API key in .env file:"
echo "   nano .env"
echo ""
echo "3. Run the analyzer:"
echo "   python main.py --input examples/sample_coverage.txt --output results/"
echo ""
echo "For help:"
echo "   python main.py --help"
echo ""
echo "========================================="