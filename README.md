# Coverage Analysis Agent with LLM Integration

An intelligent verification coverage analyzer that uses Large Language Models to generate actionable test suggestions for closing functional coverage gaps in chip verification.

## Features

- **Smart Coverage Parsing**: Extracts structured data from coverage reports
- **LLM-Powered Suggestions**: Generates specific, actionable test scenarios using AI
- **Intelligent Prioritization**: Scores suggestions based on impact, difficulty, and dependencies
- **Closure Prediction**: Estimates time to closure and identifies blocking bins
- **Multi-Provider Support**: Works with Anthropic Claude, OpenAI GPT, or local Ollama models
- **Response Caching**: Caches LLM responses to save API calls and costs
- **Comprehensive Reporting**: Generates HTML reports and JSON outputs

## Installation

### Prerequisites

- Python 3.9 or higher
- API key for Anthropic Claude or OpenAI (or local Ollama installation)

### Setup

```bash
# Clone the repository
git clone <your-repo-url>
cd coverage-analyzer

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up API key (choose one) But I Used ollama since it does not require API key configuration and it is free to use 
export ANTHROPIC_API_KEY='your-api-key-here'
export OPENAI_API_KEY='your-api-key-here'

# Or create a .env file
echo "ANTHROPIC_API_KEY=your-api-key-here" > .env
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

### Step 2: Start the ollama Server
```bash
ollama serve & (start th server)

```

### Step 3: Pull a Model
```bash
ollama pull llama2 (if it is your first time pulling it will take time)
# or
ollama pull mistral
```

### Step 4: Run
```bash
python main.py \
  --input examples/sample_coverage.txt \
  --output results/ \
  --provider ollama \
  --model llama2
```

## Usage

### Basic Usage

```bash
# Run with Anthropic Claude (default)
python main.py --input examples/sample_coverage.txt --output results/

# Run with OpenAI
python main.py --input examples/sample_coverage.txt --output results/ --provider openai

# Run with local Ollama
python main.py --input examples/sample_coverage.txt --output results/ --provider ollama --model llama2

# Enable caching to save API costs
python main.py --input examples/sample_coverage.txt --output results/ --cache

# Parser only (skip LLM)
python main.py --input examples/sample_coverage.txt --output results/ --no-llm
```

### Command Line Arguments

```
--input, -i       Path to coverage report file (required)
--output, -o      Output directory (default: output/)
--api-key         LLM API key (or set via environment variable)
--provider        LLM provider: anthropic, openai, ollama (default: anthropic)
--model           Specific model to use (optional)
--cache           Enable response caching
--no-llm          Skip LLM suggestions (parser only)
```

## Project Structure

```
coverage-analyzer/
├── main.py                 # Main entry point
├── src/
│   ├── parser.py          # Coverage report parser
│   ├── llm_agent.py       # LLM integration
│   ├── prioritizer.py     # Prioritization engine
│   ├── predictor.py       # Closure predictor
│   ├── config.py          # Configuration
│   └── utils.py           # Utility functions
├── examples/
│   ├── sample_coverage.txt           # Sample coverage report
│   └── sample_coverage_advanced.txt  # Additional example
├── requirements.txt       # Python dependencies
├── README.md             # This file
└── DESIGN_DOCUMENT.md    # Design decisions and architecture
```

## Output Files

The tool generates several output files:

1. **parsed_coverage.json** - Structured coverage data
2. **llm_suggestions.json** - Raw LLM-generated suggestions
3. **prioritized_suggestions.json** - Scored and sorted suggestions
4. **closure_prediction.json** - Closure metrics and predictions
5. **coverage_report.html** - Comprehensive HTML report

## Example Output

```json
{
  "target_bin": "cg_transfer_size.cp_burst_type.wrap",
  "priority": "high",
  "difficulty": "medium",
  "priority_score": 0.456,
  "suggestion": "Create a test sequence that configures the DMA for wrap burst mode...",
  "test_outline": [
    "1. Configure DMA channel with wrap burst type",
    "2. Set transfer size to trigger address wrapping",
    "3. Set base address near boundary (0xFFC)",
    "4. Start transfer and verify wrap behavior"
  ],
  "dependencies": ["Ensure AXI slave supports wrap bursts"],
  "reasoning": "Wrap bursts are used for cache-line fills..."
}
```

## Prioritization Algorithm

Suggestions are scored using:

```
Priority Score = (Coverage Impact × 0.4) + (Inverse Difficulty × 0.3) + (Dependency Score × 0.3)
```

Where:
- **Coverage Impact**: How much overall coverage improves (1/total_bins × 100)
- **Inverse Difficulty**: 1/difficulty_value (easy=1, medium=2, hard=3)
- **Dependency Score**: 1.0 if no dependencies, 0.5 if dependencies exist

## API Providers

### Anthropic Claude (Recommended)
```bash
export ANTHROPIC_API_KEY='your-key'
python main.py --input report.txt --provider anthropic
```

### OpenAI GPT
```bash
export OPENAI_API_KEY='your-key'
python main.py --input report.txt --provider openai
```

### Local Ollama (Free)
```bash
# Please follow the QuickStart.md file for API key set and environment set up
# Install Ollama first: https://ollama.ai
ollama pull llama2
python main.py --input report.txt --provider ollama --model llama2
```

## Advanced Features

### Response Caching

Enable caching to avoid regenerating suggestions for the same bins:

```bash
python main.py --input report.txt --cache
```

Cached responses are stored in `.cache/` directory.

### Custom Models

Specify a custom model:

```bash
# Claude
python main.py --input report.txt --provider anthropic --model claude-opus-4-20250514

# OpenAI
python main.py --input report.txt --provider openai --model gpt-4

# Ollama
python main.py --input report.txt --provider ollama --model mistral
```

## Error Handling

The tool includes comprehensive error handling:

- **Rate Limiting**: Automatic retry with exponential backoff
- **API Errors**: Graceful fallback to basic suggestions
- **Malformed Reports**: Detailed error messages for parsing issues
- **Missing API Keys**: Clear instructions for setup

## Performance Optimization

- **Caching**: Reduces API calls by 70-90% on repeated analyses
- **Batch Processing**: Processes multiple bins efficiently
- **Rate Limiting**: Respects API rate limits automatically
- **Parallel Processing**: Can be extended for large-scale analyses

## Testing

```bash
# Run tests
pytest tests/

# With coverage
pytest --cov=src tests/

# Specific test
pytest tests/test_parser.py
```

## Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch
3. Add tests for new features
4. Ensure all tests pass
5. Submit a pull request

## License

MIT License - See LICENSE file for details

## Support

For issues, questions, or contributions:
- Open an issue on GitHub
- Contact: [vmalik0920@gmail.com]

## Acknowledgments

- Anthropic Claude API for intelligent test generation
- OpenAI for GPT model support
- Ollama for local LLM support

## Roadmap

- [ ] Web UI interface
- [ ] Integration with CI/CD pipelines
- [ ] Support for additional coverage formats (VCS, Questa)
- [ ] Machine learning for pattern recognition
- [ ] Historical data analysis
- [ ] Team collaboration features