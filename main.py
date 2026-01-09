#!/usr/bin/env python3
"""
Coverage Analysis Agent with LLM Integration
Main entry point for the coverage analyzer
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from src.parser import CoverageParser
from src.llm_agent import LLMAgent
from src.prioritizer import PrioritizationEngine
from src.predictor import ClosurePredictor
from src.config import Config
from src.utils import setup_logging, save_json, load_json

logger = setup_logging()


def main():
    parser = argparse.ArgumentParser(
        description="Coverage Analysis Agent with LLM Integration"
    )
    parser.add_argument(
        "--input",
        "-i",
        type=str,
        required=True,
        help="Path to coverage report file"
    )
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default="output",
        help="Output directory for results"
    )
    parser.add_argument(
        "--api-key",
        type=str,
        help="LLM API key (or set ANTHROPIC_API_KEY env var)"
    )
    parser.add_argument(
        "--provider",
        type=str,
        choices=["anthropic", "openai", "ollama"],
        default="ollama",
        help="LLM provider to use"
    )
    parser.add_argument(
        "--model",
        type=str,
        help="Specific model to use (optional)"
    )
    parser.add_argument(
        "--cache",
        action="store_true",
        help="Enable caching of LLM responses"
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="Skip LLM suggestions (parser only)"
    )
    
    args = parser.parse_args()
    
    # Initialize config
    config = Config(
        api_key=args.api_key,
        provider=args.provider,
        model=args.model,
        enable_cache=args.cache
    )
    
    # Create output directory
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        logger.info(f"Reading coverage report from {args.input}")
        with open(args.input, 'r') as f:
            report_text = f.read()
        
        # Step 1: Parse coverage report
        logger.info("Parsing coverage report...")
        coverage_parser = CoverageParser()
        parsed_data = coverage_parser.parse(report_text)
        
        # Save parsed data
        parsed_output = output_dir / "parsed_coverage.json"
        save_json(parsed_data, parsed_output)
        logger.info(f"Parsed data saved to {parsed_output}")
        
        # Print summary
        print("\n" + "="*70)
        print("COVERAGE REPORT SUMMARY")
        print("="*70)
        print(f"Design: {parsed_data['design']}")
        print(f"Overall Coverage: {parsed_data['overall_coverage']:.2f}%")
        print(f"Total Covergroups: {len(parsed_data['covergroups'])}")
        print(f"Uncovered Bins: {len(parsed_data['uncovered_bins'])}")
        print(f"Cross Coverage Points: {len(parsed_data['cross_coverage'])}")
        print("="*70 + "\n")
        
        if args.no_llm:
            logger.info("Skipping LLM analysis (--no-llm flag set)")
            return 0
        
        # Step 2: Generate LLM suggestions
        logger.info("Generating test suggestions with LLM...")
        llm_agent = LLMAgent(config)
        suggestions = llm_agent.generate_suggestions(parsed_data)
        
        # Save raw suggestions
        suggestions_output = output_dir / "llm_suggestions.json"
        save_json({"suggestions": suggestions}, suggestions_output)
        logger.info(f"LLM suggestions saved to {suggestions_output}")
        
        # Step 3: Prioritize suggestions
        logger.info("Prioritizing suggestions...")
        prioritizer = PrioritizationEngine()
        prioritized = prioritizer.prioritize(suggestions, parsed_data)
        
        # Save prioritized suggestions
        prioritized_output = output_dir / "prioritized_suggestions.json"
        save_json({"suggestions": prioritized}, prioritized_output)
        logger.info(f"Prioritized suggestions saved to {prioritized_output}")
        
        # Step 4: Generate closure prediction
        logger.info("Generating closure prediction...")
        predictor = ClosurePredictor()
        prediction = predictor.predict(parsed_data, prioritized)
        
        # Save prediction
        prediction_output = output_dir / "closure_prediction.json"
        save_json(prediction, prediction_output)
        logger.info(f"Closure prediction saved to {prediction_output}")
        
        # Generate final report
        generate_report(parsed_data, prioritized, prediction, output_dir)
        
        # Print top suggestions
        print("\n" + "="*70)
        print("TOP 5 PRIORITIZED SUGGESTIONS")
        print("="*70)
        for i, sug in enumerate(prioritized[:5], 1):
            print(f"\n{i}. Target: {sug['target_bin']}")
            print(f"   Priority Score: {sug['priority_score']:.3f}")
            print(f"   Difficulty: {sug['difficulty']}")
            print(f"   Suggestion: {sug['suggestion'][:100]}...")
        print("\n" + "="*70 + "\n")
        
        logger.info(f"Analysis complete! Results saved to {output_dir}")
        return 0
        
    except FileNotFoundError:
        logger.error(f"Input file not found: {args.input}")
        return 1
    except Exception as e:
        logger.error(f"Error during analysis: {str(e)}", exc_info=True)
        return 1


def generate_report(parsed_data, suggestions, prediction, output_dir):
    """Generate a comprehensive HTML report"""
    report_path = output_dir / "coverage_report.html"
    
    html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Coverage Analysis Report - {parsed_data['design']}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
        h2 {{ color: #34495e; margin-top: 30px; }}
        .metric {{ display: inline-block; margin: 10px 20px; padding: 15px; background: #ecf0f1; border-radius: 5px; }}
        .metric-label {{ font-size: 12px; color: #7f8c8d; }}
        .metric-value {{ font-size: 24px; font-weight: bold; color: #2c3e50; }}
        .suggestion {{ border-left: 4px solid #3498db; padding: 15px; margin: 15px 0; background: #f8f9fa; }}
        .priority-high {{ border-left-color: #e74c3c; }}
        .priority-medium {{ border-left-color: #f39c12; }}
        .priority-low {{ border-left-color: #27ae60; }}
        .test-outline {{ background: #fff; padding: 10px; margin: 10px 0; border-radius: 4px; }}
        .prediction {{ background: #e8f4f8; padding: 20px; border-radius: 8px; margin: 20px 0; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background: #3498db; color: white; }}
        .uncovered {{ color: #e74c3c; font-weight: bold; }}
        .covered {{ color: #27ae60; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Coverage Analysis Report</h1>
        <p><strong>Design:</strong> {parsed_data['design']}</p>
        
        <div class="metric">
            <div class="metric-label">Overall Coverage</div>
            <div class="metric-value">{parsed_data['overall_coverage']:.2f}%</div>
        </div>
        <div class="metric">
            <div class="metric-label">Uncovered Bins</div>
            <div class="metric-value">{len(parsed_data['uncovered_bins'])}</div>
        </div>
        <div class="metric">
            <div class="metric-label">Suggestions Generated</div>
            <div class="metric-value">{len(suggestions)}</div>
        </div>
        
        <div class="prediction">
            <h2>Closure Prediction</h2>
            <p><strong>Estimated Time to Closure:</strong> {prediction['estimated_time_to_closure']}</p>
            <p><strong>Closure Probability:</strong> {prediction['closure_probability']}</p>
            <p><strong>Coverage Velocity:</strong> {prediction['coverage_velocity']}</p>
            {f'<p><strong>Blocking Bins:</strong> {", ".join(prediction["blocking_bins"])}</p>' if prediction['blocking_bins'] else ''}
        </div>
        
        <h2>Top Prioritized Suggestions</h2>
"""
    
    for i, sug in enumerate(suggestions[:10], 1):
        priority_class = f"priority-{sug['priority']}"
        html += f"""
        <div class="suggestion {priority_class}">
            <h3>{i}. {sug['target_bin']}</h3>
            <p><strong>Priority Score:</strong> {sug['priority_score']:.3f} | 
               <strong>Difficulty:</strong> {sug['difficulty']} | 
               <strong>Priority:</strong> {sug['priority']}</p>
            <p><strong>Suggestion:</strong> {sug['suggestion']}</p>
            <div class="test-outline">
                <strong>Test Outline:</strong>
                <ol>
                    {''.join(f'<li>{step.lstrip("0123456789. ")}</li>' for step in sug['test_outline'])}
                </ol>
            </div>
            {f'<p><strong>Dependencies:</strong> {", ".join(sug["dependencies"])}</p>' if sug.get('dependencies') else ''}
            <p><em><strong>Reasoning:</strong> {sug['reasoning']}</em></p>
        </div>
"""
    
    html += """
    </div>
</body>
</html>
"""
    
    with open(report_path, 'w') as f:
        f.write(html)
    
    logger.info(f"HTML report generated: {report_path}")


if __name__ == "__main__":
    sys.exit(main())