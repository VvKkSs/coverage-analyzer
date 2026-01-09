# Complete Deployment Guide

## Prerequisites Checklist

- [ ] Python 3.9+ installed
- [ ] Git installed
- [ ] API key from Anthropic, OpenAI, or Ollama installed
- [ ] Text editor (VS Code, nano, vim, etc.)

## Step-by-Step Installation

### 1. Project Setup

```bash
# Create project directory
mkdir coverage-analyzer
cd coverage-analyzer

# Initialize git (optional)
git init

# Create directory structure
mkdir -p src tests examples output .cache logs
touch src/__init__.py tests/__init__.py
```

### 2. Create All Required Files

Save each code artifact I provided as:

```
coverage-analyzer/
├── main.py                    # Main entry point
├── src/
│   ├── __init__.py
│   ├── parser.py             # Coverage parser
│   ├── llm_agent.py          # LLM integration
│   ├── prioritizer.py        # Prioritization engine
│   ├── predictor.py          # Closure predictor
│   ├── config.py             # Config module
│   └── utils.py              # Utilities
├── tests/
│   └── test_parser.py        # Test suite
├── examples/
│   └── sample_coverage.txt   # Sample report
├── requirements.txt          # Dependencies
├── setup.sh                  # Setup script
├── README.md                 # Documentation
├── QUICKSTART.md            # Quick start
├── DESIGN_DOCUMENT.md       # Design doc
└── PROJECT_STRUCTURE.md     # Structure doc
```

### 3. Create Additional Required Files

**.gitignore**
```bash
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
venv/
env/
ENV/

# Project
.env
.cache/
output/
logs/
*.log

# IDE
.vscode/
.idea/
*.swp
.DS_Store
EOF
```

**.env template**
```bash
cat > .env.example << 'EOF'
# Coverage Analyzer Configuration
# Copy this to .env and add your keys

# Choose ONE provider:

# Option 1: Anthropic Claude (Recommended)
ANTHROPIC_API_KEY=sk-ant-your-key-here

# Option 2: OpenAI
# OPENAI_API_KEY=sk-your-key-here

# Option 3: Ollama (Local, no key needed)
# Just install Ollama from https://ollama.ai
EOF
```

**pyproject.toml (optional, for modern Python projects)**
```bash
cat > pyproject.toml << 'EOF'
[build-system]
requires = ["setuptools>=45", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "coverage-analyzer"
version = "1.0.0"
description = "Coverage Analysis Agent with LLM Integration"
authors = [
    {name = "Your Name", email = "your.email@example.com"}
]
requires-python = ">=3.9"
dependencies = [
    "anthropic>=0.39.0",
    "openai>=1.12.0",
    "requests>=2.31.0",
    "python-dotenv>=1.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-cov>=4.1.0",
    "black>=23.0.0",
    "flake8>=6.0.0",
    "mypy>=1.0.0",
]

[tool.black]
line-length = 88
target-version = ['py39']

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = "test_*.py"
python_classes = "Test*"
python_functions = "test_*"
EOF
```

### 4. Virtual Environment Setup

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt
```

### 5. Configuration

```bash
# Copy example env file
cp .env.example .env

# Edit .env and add your API key
nano .env
# or
vim .env
# or
code .env
```

Add your key:
```bash
ANTHROPIC_API_KEY=sk-ant-api01-your-actual-key-here
```

### 6. Verify Installation

```bash
# Test Python environment
python --version  # Should be 3.9+

# Test imports
python -c "import anthropic; print('✓ Anthropic installed')"
python -c "import openai; print('✓ OpenAI installed')"

# Test parser (no API key needed)
python main.py --input examples/sample_coverage.txt --output test_output/ --no-llm

# Check output
ls test_output/
# Should see: parsed_coverage.json
```

### 7. Run Full Analysis

```bash
# With Anthropic Claude
python main.py --input examples/sample_coverage.txt --output results/

# View results
open results/coverage_report.html
# or on Linux
xdg-open results/coverage_report.html
```

## Provider-Specific Setup

### Anthropic Claude Setup

```bash
# 1. Get API key from https://console.anthropic.com/
# 2. Add to .env
echo "ANTHROPIC_API_KEY=sk-ant-your-key" >> .env

# 3. Run
python main.py --input examples/sample_coverage.txt --output results/
```

**Cost**: ~$0.01-0.05 per suggestion

### OpenAI Setup

```bash
# 1. Get API key from https://platform.openai.com/
# 2. Add to .env
echo "OPENAI_API_KEY=sk-your-key" >> .env

# 3. Run
python main.py \
  --input examples/sample_coverage.txt \
  --output results/ \
  --provider openai
```

**Cost**: ~$0.02-0.10 per suggestion

### Ollama Setup (Free, Local)

```bash
# 1. Install Ollama
# macOS:
brew install ollama

# Linux:
curl -fsSL https://ollama.ai/install.sh | sh

# Windows: Download from https://ollama.ai/download

# 2. Start Ollama service
ollama serve &

# 3. Pull a model
ollama pull llama2
# or
ollama pull mistral

# 4. Run analyzer
python main.py \
  --input examples/sample_coverage.txt \
  --output results/ \
  --provider ollama \
  --model llama2
```

**Cost**: Free (runs locally)

## Production Deployment

### Docker Deployment

**Dockerfile**
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create directories
RUN mkdir -p output .cache logs

# Set environment
ENV PYTHONUNBUFFERED=1

# Entry point
ENTRYPOINT ["python", "main.py"]
```

**Build and Run**
```bash
# Build image
docker build -t coverage-analyzer .

# Run with API key
docker run -it \
  -e ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY \
  -v $(pwd)/reports:/app/reports \
  -v $(pwd)/results:/app/output \
  coverage-analyzer --input /app/reports/coverage.txt --output /app/output
```

### CI/CD Integration

**GitHub Actions Example**

`.github/workflows/coverage-analysis.yml`
```yaml
name: Coverage Analysis

on:
  push:
    paths:
      - 'coverage_reports/**'

jobs:
  analyze:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
      
      - name: Run coverage analysis
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
        run: |
          python main.py \
            --input coverage_reports/latest.txt \
            --output results/ \
            --cache
      
      - name: Upload results
        uses: actions/upload-artifact@v3
        with:
          name: coverage-analysis
          path: results/
```

**GitLab CI Example**

`.gitlab-ci.yml`
```yaml
coverage_analysis:
  image: python:3.11
  script:
    - pip install -r requirements.txt
    - python main.py --input $COVERAGE_REPORT --output results/ --cache
  artifacts:
    paths:
      - results/
    expire_in: 1 week
  only:
    - merge_requests
```

### Cloud Deployment

**AWS Lambda**

```python
# lambda_handler.py
import json
import os
from main import main
import sys

def lambda_handler(event, context):
    # Parse S3 event
    bucket = event['Records'][0]['s3']['bucket']['name']
    key = event['Records'][0]['s3']['object']['key']
    
    # Download coverage report from S3
    # Run analysis
    # Upload results to S3
    
    return {
        'statusCode': 200,
        'body': json.dumps('Analysis complete')
    }
```

## Monitoring & Maintenance

### Logging

```bash
# View logs
tail -f coverage_analyzer.log

# Search logs
grep ERROR coverage_analyzer.log

# Monitor in real-time
watch -n 1 tail -n 20 coverage_analyzer.log
```

### Cache Management

```bash
# View cache size
du -sh .cache/

# Clear cache
rm -rf .cache/*

# View cache contents
ls -lh .cache/

# Clear old cache (older than 7 days)
find .cache -name "*.json" -mtime +7 -delete
```

### Performance Monitoring

```bash
# Time execution
time python main.py --input report.txt --output results/

# Memory usage
/usr/bin/time -v python main.py --input report.txt --output results/

# Profile code
python -m cProfile -o profile.stats main.py --input report.txt --output results/
```

## Troubleshooting

### Common Issues

**Issue: ModuleNotFoundError**
```bash
# Solution: Install dependencies
pip install -r requirements.txt
```

**Issue: API Rate Limit**
```bash
# Solution: Enable caching
python main.py --input report.txt --cache

# Or add delay in src/llm_agent.py
time.sleep(1)  # Between requests
```

**Issue: Out of Memory**
```bash
# Solution: Process in batches
# Edit src/llm_agent.py to process 50 bins at a time
```

**Issue: Slow Performance**
```bash
# Solution 1: Use faster model
python main.py --input report.txt --provider openai --model gpt-3.5-turbo

# Solution 2: Enable parallel processing
# Edit src/llm_agent.py to use ThreadPoolExecutor
```

### Health Checks

```bash
# Check Python version
python --version

# Check dependencies
pip list | grep -E "anthropic|openai"

# Test API connection
python -c "from anthropic import Anthropic; client = Anthropic(); print('✓ API OK')"

# Validate coverage report
python -c "from src.utils import validate_coverage_report; print(validate_coverage_report(open('examples/sample_coverage.txt').read()))"
```

## Backup & Recovery

### Backup Important Data

```bash
# Backup cache
tar -czf cache_backup_$(date +%Y%m%d).tar.gz .cache/

# Backup results
tar -czf results_backup_$(date +%Y%m%d).tar.gz output/

# Backup configuration
cp .env .env.backup
```

### Recovery

```bash
# Restore cache
tar -xzf cache_backup_20250102.tar.gz

# Restore results
tar -xzf results_backup_20250102.tar.gz
```

## Scaling Considerations

### For Large Coverage Reports (100K+ bins)

```bash
# Use sampling
python main.py --input large_report.txt --sample-rate 0.1

# Process in batches
split -l 1000 large_report.txt chunk_
for f in chunk_*; do
    python main.py --input $f --output results_$f/
done

# Parallel processing
parallel -j 4 python main.py --input {} --output results_{} ::: report_*.txt
```

## Security Best Practices

1. **Never commit .env file**
```bash
# Add to .gitignore
echo ".env" >> .gitignore
```

2. **Use environment variables in production**
```bash
export ANTHROPIC_API_KEY="your-key"
python main.py --input report.txt
```

3. **Rotate API keys regularly**
```bash
# Update key in .env
# Test with new key
# Revoke old key
```

4. **Secure cache directory**
```bash
chmod 700 .cache
```

## Next Steps

1. **Run your first analysis**: Use the sample report
2. **Try your own reports**: Replace with your coverage data
3. **Experiment with providers**: Test different LLMs
4. **Customize**: Adjust weights and prompts
5. **Integrate**: Add to your CI/CD pipeline
6. **Scale**: Handle larger reports efficiently

## Support

- **Documentation**: README.md, QUICKSTART.md
- **Issues**: GitHub Issues
- **Email**: your-email@example.com

---

**Ready to deploy!** Start with QUICKSTART.md for a 5-minute setup, or follow this guide for production deployment.