# Quick Start Guide

Get the Coverage Analyzer running in 5 minutes!

## Option 1: Using Anthropic Claude (Recommended)

### Step 1: Get API Key
1. Go to https://console.anthropic.com/
2. Sign up or log in
3. Navigate to API Keys
4. Create a new API key
5. Copy the key (starts with `sk-ant-...`)

### Step 2: Setup
```bash
# Clone repository
git clone <your-repo>
cd coverage-analyzer

# Run setup script
chmod +x setup.sh
./setup.sh

# Activate virtual environment
source venv/bin/activate

# Add API key to .env
echo "ANTHROPIC_API_KEY=your-key-here" > .env
```

### Step 3: Run
```bash
python main.py --input examples/sample_coverage.txt --output results/
```

### Step 4: View Results
```bash
# Check console output for summary
# View detailed report
open results/coverage_report.html

# Or check JSON files
cat results/prioritized_suggestions.json | jq .
```

## Option 2: Using OpenAI

```bash
# Setup same as above

# Add OpenAI key to .env
echo "OPENAI_API_KEY=your-key-here" > .env

# Run with OpenAI
python main.py \
  --input examples/sample_coverage.txt \
  --output results/ \
  --provider openai
```

## Option 3: Using Ollama (Free, Local)

### Step 1: Install Ollama
```bash
# On macOS
brew install ollama

# On Linux
curl -fsSL https://ollama.ai/install.sh | sh

# On Windows
# Download from https://ollama.ai/download
```

### Step 2: Pull a Model
```bash
ollama pull llama2
# or
ollama pull mistral
```

### Step 3: Run
```bash
python main.py \
  --input examples/sample_coverage.txt \
  --output results/ \
  --provider ollama \
  --model llama2
```

## Testing Your Setup

### Run Parser Only (No LLM needed)
```bash
python main.py \
  --input examples/sample_coverage.txt \
  --output results/ \
  --no-llm
```

This will parse the coverage report and show structure without making LLM calls.

### Run with Caching
```bash
python main.py \
  --input examples/sample_coverage.txt \
  --output results/ \
  --cache
```

First run calls LLM, subsequent runs use cache (instant + free).

## Understanding Output

### Console Output
```
======================================================================
COVERAGE REPORT SUMMARY
======================================================================
Design: dma_controller
Overall Coverage: 54.84%
Total Covergroups: 3
Uncovered Bins: 10
Cross Coverage Points: 1
======================================================================

======================================================================
TOP 5 PRIORITIZED SUGGESTIONS
======================================================================

1. Target: cg_transfer_size.cp_burst_type.wrap
   Priority Score: 0.456
   Difficulty: medium
   Suggestion: Create a test sequence that configures...
```

### Generated Files

**results/parsed_coverage.json** - Structured coverage data
```json
{
  "design": "dma_controller",
  "overall_coverage": 54.84,
  "covergroups": [...],
  "uncovered_bins": [...]
}
```

**results/prioritized_suggestions.json** - Ranked test suggestions
```json
{
  "suggestions": [
    {
      "target_bin": "...",
      "priority_score": 0.456,
      "suggestion": "...",
      "test_outline": [...]
    }
  ]
}
```

**results/coverage_report.html** - Visual report (open in browser)

**results/closure_prediction.json** - Time and probability estimates
```json
{
  "estimated_time_to_closure": "12.5 hours",
  "closure_probability": "High (85%)",
  "blocking_bins": [...]
}
```

## Common Issues

### Issue: "API key required"
**Solution**: Set API key in .env file or pass with `--api-key`

### Issue: "Rate limit exceeded"
**Solution**: Enable caching with `--cache` flag

### Issue: "Module not found"
**Solution**: Activate virtual environment
```bash
source venv/bin/activate
pip install -r requirements.txt
```

### Issue: "No suggestions generated"
**Solution**: Check that coverage report format is correct. Try `--no-llm` first to test parser.

## Next Steps

1. **Try your own coverage report**:
   ```bash
   python main.py --input /path/to/your/report.txt --output my_results/
   ```

2. **Experiment with providers**:
   ```bash
   # Try different models
   python main.py --input report.txt --provider anthropic --model claude-opus-4-20250514
   python main.py --input report.txt --provider openai --model gpt-4
   ```

3. **Customize prioritization** (edit `src/prioritizer.py`):
   ```python
   # Adjust weights
   COVERAGE_IMPACT_WEIGHT = 0.5  # Emphasize coverage
   INVERSE_DIFFICULTY_WEIGHT = 0.3
   DEPENDENCY_WEIGHT = 0.2
   ```

4. **Integrate with CI/CD**:
   ```bash
   # In your CI pipeline
   python main.py --input $COVERAGE_REPORT --output results/ --no-llm
   # Upload results/ artifacts
   ```

## Getting Help

- Check `README.md` for detailed documentation
- Review `DESIGN_DOCUMENT.md` for architecture details
- Run `python main.py --help` for all options
- Check logs in `coverage_analyzer.log`

## Tips for Best Results

1. **Use caching**: Save 90% on API costs
2. **Start with parser**: Validate report format with `--no-llm`
3. **Try different models**: Claude for quality, GPT-4 for speed, Ollama for free
4. **Review suggestions**: LLM output should be validated by engineers
5. **Iterate**: Use feedback to improve prompts over time

Happy Coverage Hunting! 🎯