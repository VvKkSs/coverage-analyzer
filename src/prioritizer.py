"""
Prioritization Engine
Scores and ranks test suggestions based on impact, difficulty, and dependencies
"""

from typing import Dict, List, Any
import logging

logger = logging.getLogger(__name__)


class PrioritizationEngine:
    """Engine for prioritizing test suggestions"""
    
    # Scoring weights (must sum to 1.0)
    COVERAGE_IMPACT_WEIGHT = 0.4
    INVERSE_DIFFICULTY_WEIGHT = 0.3
    DEPENDENCY_WEIGHT = 0.3
    
    # Difficulty multipliers
    DIFFICULTY_MAP = {
        "easy": 1,
        "medium": 2,
        "hard": 3
    }
    
    def __init__(self):
        logger.info("Initialized prioritization engine")
    
    def prioritize(
        self, 
        suggestions: List[Dict[str, Any]], 
        parsed_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Prioritize suggestions using scoring algorithm
        
        Priority Score = (Coverage Impact × 0.4) + (Inverse Difficulty × 0.3) + (Dependency Score × 0.3)
        
        Args:
            suggestions: List of test suggestions
            parsed_data: Parsed coverage data for context
            
        Returns:
            Sorted list of suggestions with priority scores
        """
        
        # Calculate total bins for coverage impact
        total_bins = self._calculate_total_bins(parsed_data)
        
        # Score each suggestion
        for suggestion in suggestions:
            score = self._calculate_priority_score(
                suggestion, 
                total_bins, 
                parsed_data
            )
            suggestion["priority_score"] = score
        
        # Sort by priority score (descending)
        sorted_suggestions = sorted(
            suggestions, 
            key=lambda x: x["priority_score"], 
            reverse=True
        )
        
        # Update priority levels based on score distribution
        self._assign_priority_levels(sorted_suggestions)
        
        logger.info(f"Prioritized {len(suggestions)} suggestions")
        return sorted_suggestions
    
    def _calculate_priority_score(
        self, 
        suggestion: Dict[str, Any], 
        total_bins: int,
        parsed_data: Dict[str, Any]
    ) -> float:
        """Calculate priority score for a suggestion"""
        
        # Component 1: Coverage Impact
        # How much coverage improves by hitting this bin
        coverage_impact = (1.0 / total_bins) * 100 if total_bins > 0 else 0
        
        # Boost for covergroups with very low coverage
        covergroup_name = self._extract_covergroup_name(suggestion["target_bin"])
        cg_coverage = self._get_covergroup_coverage(covergroup_name, parsed_data)
        if cg_coverage < 50:
            coverage_impact *= 1.5  # 50% boost for struggling covergroups
        
        # Component 2: Inverse Difficulty
        difficulty = suggestion.get("difficulty", "medium")
        difficulty_value = self.DIFFICULTY_MAP.get(difficulty, 2)
        inverse_difficulty = 1.0 / difficulty_value
        
        # Component 3: Dependency Score
        dependencies = suggestion.get("dependencies", [])
        dependency_score = 1.0 if len(dependencies) == 0 else 0.5
        
        # If dependencies list is empty or all dependencies are simple
        if dependencies:
            # Further reduce score if dependencies seem complex
            complex_keywords = ["error injection", "modify", "hardware", "synthesize"]
            if any(any(kw in dep.lower() for kw in complex_keywords) 
                   for dep in dependencies):
                dependency_score *= 0.8
        
        # Calculate final score
        score = (
            coverage_impact * self.COVERAGE_IMPACT_WEIGHT +
            inverse_difficulty * self.INVERSE_DIFFICULTY_WEIGHT +
            dependency_score * self.DEPENDENCY_WEIGHT
        )
        
        return score
    
    def _calculate_total_bins(self, parsed_data: Dict[str, Any]) -> int:
        """Calculate total number of bins across all covergroups"""
        total = 0
        
        # Count regular bins
        for cg in parsed_data.get("covergroups", []):
            for cp in cg.get("coverpoints", []):
                total += len(cp.get("bins", []))
        
        # Count cross coverage bins
        for cc in parsed_data.get("cross_coverage", []):
            total += len(cc.get("bins", []))
        
        return total
    
    def _extract_covergroup_name(self, target_bin: str) -> str:
        """Extract covergroup name from target bin string"""
        parts = target_bin.split(".")
        return parts[0] if parts else ""
    
    def _get_covergroup_coverage(
        self, 
        covergroup_name: str, 
        parsed_data: Dict[str, Any]
    ) -> float:
        """Get coverage percentage for a specific covergroup"""
        for cg in parsed_data.get("covergroups", []):
            if cg["name"] == covergroup_name:
                return cg["coverage"]
        
        # Check cross coverage
        for cc in parsed_data.get("cross_coverage", []):
            if cc["name"] == covergroup_name:
                return cc["coverage"]
        
        return 50.0  # Default if not found
    
    def _assign_priority_levels(self, suggestions: List[Dict[str, Any]]):
        """Assign priority levels (high/medium/low) based on score distribution"""
        if not suggestions:
            return
        
        scores = [s["priority_score"] for s in suggestions]
        max_score = max(scores)
        min_score = min(scores)
        score_range = max_score - min_score
        
        if score_range == 0:
            # All scores are the same
            for s in suggestions:
                s["priority"] = "medium"
            return
        
        # Use percentile-based thresholds
        # Top 30% = high, middle 40% = medium, bottom 30% = low
        high_threshold = max_score - (score_range * 0.3)
        low_threshold = min_score + (score_range * 0.3)
        
        for suggestion in suggestions:
            score = suggestion["priority_score"]
            if score >= high_threshold:
                suggestion["priority"] = "high"
            elif score <= low_threshold:
                suggestion["priority"] = "low"
            else:
                suggestion["priority"] = "medium"
    
    def get_prioritization_report(
        self, 
        suggestions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate a report on prioritization results"""
        
        if not suggestions:
            return {
                "total_suggestions": 0,
                "priority_distribution": {},
                "difficulty_distribution": {},
                "avg_score": 0.0
            }
        
        priority_dist = {"high": 0, "medium": 0, "low": 0}
        difficulty_dist = {"easy": 0, "medium": 0, "hard": 0}
        
        for s in suggestions:
            priority_dist[s.get("priority", "medium")] += 1
            difficulty_dist[s.get("difficulty", "medium")] += 1
        
        avg_score = sum(s["priority_score"] for s in suggestions) / len(suggestions)
        
        return {
            "total_suggestions": len(suggestions),
            "priority_distribution": priority_dist,
            "difficulty_distribution": difficulty_dist,
            "avg_score": avg_score,
            "score_range": {
                "min": min(s["priority_score"] for s in suggestions),
                "max": max(s["priority_score"] for s in suggestions)
            }
        }
    
    def filter_by_priority(
        self, 
        suggestions: List[Dict[str, Any]], 
        priority: str
    ) -> List[Dict[str, Any]]:
        """Filter suggestions by priority level"""
        return [s for s in suggestions if s.get("priority") == priority]
    
    def filter_by_difficulty(
        self, 
        suggestions: List[Dict[str, Any]], 
        difficulty: str
    ) -> List[Dict[str, Any]]:
        """Filter suggestions by difficulty level"""
        return [s for s in suggestions if s.get("difficulty") == difficulty]
    
    def get_quick_wins(
        self, 
        suggestions: List[Dict[str, Any]], 
        count: int = 5
    ) -> List[Dict[str, Any]]:
        """Get top 'quick win' suggestions (easy + high/medium priority)"""
        quick_wins = [
            s for s in suggestions 
            if s.get("difficulty") == "easy" 
            and s.get("priority") in ["high", "medium"]
        ]
        return sorted(
            quick_wins, 
            key=lambda x: x["priority_score"], 
            reverse=True
        )[:count]
    
    def get_blocking_items(
        self, 
        suggestions: List[Dict[str, Any]], 
        count: int = 5
    ) -> List[Dict[str, Any]]:
        """Get items that may block coverage closure"""
        blocking = [
            s for s in suggestions 
            if s.get("difficulty") == "hard" 
            and len(s.get("dependencies", [])) > 1
        ]
        return sorted(
            blocking, 
            key=lambda x: x["priority_score"], 
            reverse=True
        )[:count]