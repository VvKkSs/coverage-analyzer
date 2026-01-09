"""
src/utils.py - Utility Functions
"""

import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict


def setup_logging(level=logging.INFO) -> logging.Logger:
    """Setup logging configuration"""
    
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('coverage_analyzer.log')
        ]
    )
    
    return logging.getLogger(__name__)


def save_json(data: Dict[str, Any], filepath: Path):
    """Save data as JSON file"""
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)


def load_json(filepath: Path) -> Dict[str, Any]:
    """Load data from JSON file"""
    with open(filepath, 'r') as f:
        return json.load(f)


def format_time(hours: float) -> str:
    """Format hours into human-readable time"""
    if hours < 1:
        return f"{int(hours * 60)} minutes"
    elif hours < 8:
        return f"{hours:.1f} hours"
    elif hours < 40:
        days = hours / 8
        return f"{days:.1f} days"
    else:
        weeks = hours / 40
        return f"{weeks:.1f} weeks"


def validate_coverage_report(report_text: str) -> bool:
    """Validate that the text looks like a coverage report"""
    required_keywords = ["Coverage", "Design", "bin", "hits"]
    return all(keyword in report_text for keyword in required_keywords)


def calculate_coverage_gap(current: float, target: float = 100.0) -> float:
    """Calculate coverage gap percentage"""
    return max(0, target - current)


def get_coverage_grade(coverage: float) -> str:
    """Get letter grade for coverage percentage"""
    if coverage >= 95:
        return "A+ (Excellent)"
    elif coverage >= 90:
        return "A (Very Good)"
    elif coverage >= 80:
        return "B (Good)"
    elif coverage >= 70:
        return "C (Fair)"
    elif coverage >= 60:
        return "D (Poor)"
    else:
        return "F (Needs Attention)"