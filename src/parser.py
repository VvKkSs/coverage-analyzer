"""
Coverage Report Parser
Extracts structured data from functional coverage reports
"""

import re
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class Bin:
    """Represents a coverage bin"""
    name: str
    range: str
    hits: int
    covered: bool


@dataclass
class Coverpoint:
    """Represents a coverpoint with multiple bins"""
    name: str
    bins: List[Dict[str, Any]]


@dataclass
class Covergroup:
    """Represents a covergroup with coverpoints"""
    name: str
    coverage: float
    coverpoints: List[Dict[str, Any]]


@dataclass
class CrossCoverage:
    """Represents cross coverage between multiple coverpoints"""
    name: str
    coverage: float
    bins: List[Dict[str, Any]]
    uncovered: List[str]


class CoverageParser:
    """Parser for functional coverage reports"""
    
    # Regular expressions for parsing
    DESIGN_RE = re.compile(r'Design:\s*(.+)')
    DATE_RE = re.compile(r'Date:\s*(.+)')
    OVERALL_COV_RE = re.compile(r'Overall Coverage:\s*([\d.]+)%')
    COVERGROUP_RE = re.compile(r'Covergroup:\s*(.+)')
    COVERAGE_RE = re.compile(r'Coverage:\s*([\d.]+)%\s*\((\d+)/(\d+)\s*bins?\)')
    COVERPOINT_RE = re.compile(r'Coverpoint:\s*(.+)')
    BIN_RE = re.compile(r'bin\s+(\w+)(\[.*?\])?\s+hits:\s*(\d+)\s+(covered|UNCOVERED)')
    CROSS_COV_RE = re.compile(r'Cross Coverage:\s*(.+)')
    CROSS_BIN_RE = re.compile(r'<(.+?)>\s+hits:\s*(\d+)\s+(covered|UNCOVERED)')
    
    def __init__(self):
        self.reset()
    
    def reset(self):
        """Reset parser state"""
        self.design = ""
        self.date = ""
        self.overall_coverage = 0.0
        self.covergroups: List[Covergroup] = []
        self.uncovered_bins: List[Dict[str, str]] = []
        self.cross_coverage: List[CrossCoverage] = []
        
        # Parsing state
        self.current_covergroup: Optional[Dict] = None
        self.current_coverpoint: Optional[Dict] = None
        self.current_cross: Optional[Dict] = None
        self.in_cross_section = False
    
    def parse(self, report_text: str) -> Dict[str, Any]:
        """
        Parse a coverage report and return structured data
        
        Args:
            report_text: Raw coverage report text
            
        Returns:
            Dictionary containing parsed coverage data
        """
        self.reset()
        lines = report_text.strip().split('\n')
        
        for line_num, line in enumerate(lines, 1):
            try:
                self._parse_line(line.strip())
            except Exception as e:
                logger.warning(f"Error parsing line {line_num}: {line[:50]}... - {e}")
        
        # Finalize any remaining structures
        self._finalize_current_structures()
        
        result = {
            "design": self.design,
            "date": self.date,
            "overall_coverage": self.overall_coverage,
            "covergroups": [self._covergroup_to_dict(cg) for cg in self.covergroups],
            "uncovered_bins": self.uncovered_bins,
            "cross_coverage": [self._cross_to_dict(cc) for cc in self.cross_coverage]
        }
        
        logger.info(f"Parsed {len(self.covergroups)} covergroups, "
                   f"{len(self.uncovered_bins)} uncovered bins, "
                   f"{len(self.cross_coverage)} cross coverage points")
        
        return result
    
    def _parse_line(self, line: str):
        """Parse a single line of the coverage report"""
        if not line or line.startswith('=') or line.startswith('-'):
            return
        
        # Check for design name
        if match := self.DESIGN_RE.match(line):
            self.design = match.group(1).strip()
            return
        
        # Check for date
        if match := self.DATE_RE.match(line):
            self.date = match.group(1).strip()
            return
        
        # Check for overall coverage
        if match := self.OVERALL_COV_RE.match(line):
            self.overall_coverage = float(match.group(1))
            return
        
        # Check for covergroup
        if match := self.COVERGROUP_RE.match(line):
            self._finalize_covergroup()
            self.current_covergroup = {
                "name": match.group(1).strip(),
                "coverage": 0.0,
                "coverpoints": []
            }
            self.in_cross_section = False
            return
        
        # Check for cross coverage
        if match := self.CROSS_COV_RE.match(line):
            self._finalize_current_structures()
            self.current_cross = {
                "name": match.group(1).strip(),
                "coverage": 0.0,
                "bins": [],
                "uncovered": []
            }
            self.in_cross_section = True
            return
        
        # Check for coverage percentage
        if match := self.COVERAGE_RE.match(line):
            coverage = float(match.group(1))
            if self.in_cross_section and self.current_cross:
                self.current_cross["coverage"] = coverage
            elif self.current_covergroup:
                self.current_covergroup["coverage"] = coverage
            return
        
        # Check for coverpoint
        if match := self.COVERPOINT_RE.match(line):
            if not self.in_cross_section:
                self._finalize_coverpoint()
                self.current_coverpoint = {
                    "name": match.group(1).strip(),
                    "bins": []
                }
            return
        
        # Check for bin
        if match := self.BIN_RE.match(line):
            if self.current_coverpoint:
                self._parse_bin(match)
            return
        
        # Check for cross coverage bin
        if match := self.CROSS_BIN_RE.match(line):
            if self.current_cross:
                self._parse_cross_bin(match)
            return
    
    def _parse_bin(self, match):
        """Parse a regular bin"""
        name = match.group(1)
        range_str = match.group(2) if match.group(2) else ""
        hits = int(match.group(3))
        covered = match.group(4) == "covered"
        
        bin_data = {
            "name": name,
            "range": range_str,
            "hits": hits,
            "covered": covered
        }
        
        self.current_coverpoint["bins"].append(bin_data)
        
        # Track uncovered bins
        if not covered and self.current_covergroup:
            self.uncovered_bins.append({
                "covergroup": self.current_covergroup["name"],
                "coverpoint": self.current_coverpoint["name"],
                "bin": name + range_str
            })
    
    def _parse_cross_bin(self, match):
        """Parse a cross coverage bin"""
        combination = match.group(1)
        hits = int(match.group(2))
        covered = match.group(3) == "covered"
        
        bin_data = {
            "combination": combination,
            "hits": hits,
            "covered": covered
        }
        
        self.current_cross["bins"].append(bin_data)
        
        if not covered:
            self.current_cross["uncovered"].append(f"<{combination}>")
    
    def _finalize_coverpoint(self):
        """Finalize current coverpoint"""
        if self.current_coverpoint and self.current_covergroup:
            self.current_covergroup["coverpoints"].append(self.current_coverpoint)
            self.current_coverpoint = None
    
    def _finalize_covergroup(self):
        """Finalize current covergroup"""
        self._finalize_coverpoint()
        if self.current_covergroup:
            self.covergroups.append(self.current_covergroup)
            self.current_covergroup = None
    
    def _finalize_cross(self):
        """Finalize current cross coverage"""
        if self.current_cross:
            self.cross_coverage.append(self.current_cross)
            self.current_cross = None
    
    def _finalize_current_structures(self):
        """Finalize all current parsing structures"""
        self._finalize_covergroup()
        self._finalize_cross()
    
    def _covergroup_to_dict(self, cg) -> Dict:
        """Convert covergroup to dictionary"""
        if isinstance(cg, dict):
            return cg
        return cg
    
    def _cross_to_dict(self, cc) -> Dict:
        """Convert cross coverage to dictionary"""
        if isinstance(cc, dict):
            return cc
        return cc
    
    def get_uncovered_bins_by_covergroup(self) -> Dict[str, List[Dict]]:
        """Group uncovered bins by covergroup"""
        grouped = {}
        for bin_info in self.uncovered_bins:
            cg_name = bin_info["covergroup"]
            if cg_name not in grouped:
                grouped[cg_name] = []
            grouped[cg_name].append(bin_info)
        return grouped
    
    def get_coverage_summary(self) -> Dict[str, Any]:
        """Get a summary of coverage statistics"""
        total_bins = sum(
            len(cp["bins"]) 
            for cg in self.covergroups 
            for cp in cg["coverpoints"]
        )
        
        covered_bins = sum(
            sum(1 for b in cp["bins"] if b["covered"])
            for cg in self.covergroups 
            for cp in cg["coverpoints"]
        )
        
        return {
            "total_covergroups": len(self.covergroups),
            "total_bins": total_bins,
            "covered_bins": covered_bins,
            "uncovered_bins": len(self.uncovered_bins),
            "coverage_percentage": self.overall_coverage,
            "cross_coverage_points": len(self.cross_coverage)
        }