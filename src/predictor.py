"""
Coverage Closure Predictor
Predicts time to closure, closure probability, and identifies blocking bins
"""

from typing import Dict, List, Any
import logging
import math

logger = logging.getLogger(__name__)


class ClosurePredictor:
    """Predicts coverage closure metrics"""
    
    # Time estimates per difficulty (in hours)
    TIME_ESTIMATES = {
        "easy": 1.0,
        "medium": 2.5,
        "hard": 5.0
    }
    
    # Complexity multipliers based on dependencies
    DEPENDENCY_MULTIPLIER = {
        0: 1.0,
        1: 1.2,
        2: 1.5,
        3: 2.0
    }
    
    def __init__(self):
        logger.info("Initialized closure predictor")
    
    def predict(
        self, 
        parsed_data: Dict[str, Any], 
        suggestions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Predict coverage closure metrics
        
        Args:
            parsed_data: Parsed coverage data
            suggestions: Prioritized test suggestions
            
        Returns:
            Dictionary with prediction metrics
        """
        
        # Calculate time to closure
        estimated_time = self._estimate_time_to_closure(suggestions)
        
        # Calculate closure probability
        closure_prob = self._calculate_closure_probability(
            parsed_data, 
            suggestions
        )
        
        # Identify blocking bins
        blocking_bins = self._identify_blocking_bins(suggestions)
        
        # Calculate coverage velocity
        coverage_velocity = self._calculate_coverage_velocity(
            parsed_data, 
            suggestions
        )
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            parsed_data, 
            suggestions, 
            closure_prob
        )
        
        prediction = {
            "estimated_time_to_closure": estimated_time,
            "closure_probability": closure_prob,
            "blocking_bins": blocking_bins,
            "coverage_velocity": coverage_velocity,
            "recommendations": recommendations,
            "risk_assessment": self._assess_risk(suggestions, closure_prob),
            "quick_wins": self._identify_quick_wins(suggestions),
            "difficulty_breakdown": self._get_difficulty_breakdown(suggestions)
        }
        
        logger.info(f"Closure prediction: {estimated_time}, probability: {closure_prob}")
        return prediction
    
    def _estimate_time_to_closure(self, suggestions: List[Dict[str, Any]]) -> str:
        """Estimate time required to close all coverage gaps"""
        
        if not suggestions:
            return "0 hours"
        
        total_hours = 0.0
        
        for suggestion in suggestions:
            difficulty = suggestion.get("difficulty", "medium")
            base_time = self.TIME_ESTIMATES.get(difficulty, 2.5)
            
            # Adjust for dependencies
            num_deps = len(suggestion.get("dependencies", []))
            dep_mult = self.DEPENDENCY_MULTIPLIER.get(
                min(num_deps, 3), 
                2.0
            )
            
            # Adjust for priority (high priority items might need more careful implementation)
            priority = suggestion.get("priority", "medium")
            priority_mult = 1.2 if priority == "high" else 1.0
            
            total_hours += base_time * dep_mult * priority_mult
        
        # Add overhead for integration and debugging (20%)
        total_hours *= 1.2
        
        # Format output
        if total_hours < 8:
            return f"{total_hours:.1f} hours"
        elif total_hours < 40:
            days = total_hours / 8
            return f"{days:.1f} days ({total_hours:.0f} hours)"
        else:
            weeks = total_hours / 40
            return f"{weeks:.1f} weeks ({total_hours:.0f} hours)"
    
    def _calculate_closure_probability(
        self, 
        parsed_data: Dict[str, Any], 
        suggestions: List[Dict[str, Any]]
    ) -> str:
        """Calculate probability of achieving 100% coverage"""
        
        # Start with base probability based on current coverage
        current_coverage = parsed_data.get("overall_coverage", 0)
        
        if current_coverage >= 90:
            base_prob = 95
        elif current_coverage >= 75:
            base_prob = 85
        elif current_coverage >= 50:
            base_prob = 70
        else:
            base_prob = 55
        
        # Reduce based on hard bins
        hard_count = sum(1 for s in suggestions if s.get("difficulty") == "hard")
        total_count = len(suggestions)
        
        if total_count > 0:
            hard_ratio = hard_count / total_count
            base_prob -= int(hard_ratio * 20)
        
        # Reduce based on bins with many dependencies
        high_dep_count = sum(
            1 for s in suggestions 
            if len(s.get("dependencies", [])) > 2
        )
        if total_count > 0:
            dep_ratio = high_dep_count / total_count
            base_prob -= int(dep_ratio * 15)
        
        # Check for potential blocking bins
        blocking_indicators = [
            "hardware", "synthesize", "unsupported", "impossible",
            "not implemented", "testbench limitation"
        ]
        
        blocking_count = 0
        for suggestion in suggestions:
            text = (
                suggestion.get("suggestion", "") + 
                " ".join(suggestion.get("dependencies", []))
            ).lower()
            if any(indicator in text for indicator in blocking_indicators):
                blocking_count += 1
        
        if blocking_count > 0:
            base_prob -= min(blocking_count * 5, 20)
        
        # Ensure probability is in valid range
        base_prob = max(10, min(base_prob, 99))
        
        # Format as percentage range
        if base_prob >= 85:
            return f"High ({base_prob}%)"
        elif base_prob >= 65:
            return f"Medium ({base_prob}%)"
        else:
            return f"Low ({base_prob}%)"
    
    def _identify_blocking_bins(self, suggestions: List[Dict[str, Any]]) -> List[str]:
        """Identify bins that may be impossible or very difficult to cover"""
        
        blocking = []
        
        # Criteria for blocking bins:
        # 1. Hard difficulty + multiple dependencies
        # 2. Contains keywords suggesting testbench limitations
        # 3. Very low priority score (might indicate fundamental issues)
        
        blocking_keywords = [
            "hardware not present",
            "unsupported",
            "impossible",
            "testbench limitation",
            "requires synthesis",
            "not implemented in testbench",
            "missing functionality"
        ]
        
        for suggestion in suggestions:
            is_blocking = False
            
            # Check difficulty and dependencies
            if (suggestion.get("difficulty") == "hard" and 
                len(suggestion.get("dependencies", [])) > 2):
                is_blocking = True
            
            # Check for blocking keywords
            text = (
                suggestion.get("suggestion", "") + 
                " ".join(suggestion.get("dependencies", [])) +
                suggestion.get("reasoning", "")
            ).lower()
            
            if any(keyword in text for keyword in blocking_keywords):
                is_blocking = True
            
            # Check if marked as fallback (LLM couldn't generate proper suggestion)
            if suggestion.get("is_fallback", False):
                is_blocking = True
            
            if is_blocking:
                blocking.append(suggestion["target_bin"])
        
        return blocking[:10]  # Return top 10 blocking bins
    
    def _calculate_coverage_velocity(
        self, 
        parsed_data: Dict[str, Any], 
        suggestions: List[Dict[str, Any]]
    ) -> str:
        """Calculate average coverage gain per test"""
        
        current_coverage = parsed_data.get("overall_coverage", 0)
        remaining_coverage = 100 - current_coverage
        
        if not suggestions:
            return "N/A"
        
        # Average coverage per bin
        avg_per_bin = remaining_coverage / len(suggestions)
        
        return f"{avg_per_bin:.2f}% per test"
    
    def _generate_recommendations(
        self, 
        parsed_data: Dict[str, Any], 
        suggestions: List[Dict[str, Any]],
        closure_prob: str
    ) -> List[str]:
        """Generate actionable recommendations"""
        
        recommendations = []
        
        # Check current coverage
        current_coverage = parsed_data.get("overall_coverage", 0)
        
        if current_coverage < 50:
            recommendations.append(
                "Focus on high-impact, low-difficulty bins first to build momentum"
            )
        
        # Check for many hard bins
        hard_count = sum(1 for s in suggestions if s.get("difficulty") == "hard")
        if hard_count > len(suggestions) * 0.4:
            recommendations.append(
                f"High proportion of hard bins ({hard_count}/{len(suggestions)}). "
                "Consider testbench enhancements or alternate test strategies"
            )
        
        # Check for dependency issues
        high_dep_count = sum(
            1 for s in suggestions 
            if len(s.get("dependencies", [])) > 1
        )
        if high_dep_count > len(suggestions) * 0.3:
            recommendations.append(
                "Many bins have dependencies. Resolve infrastructure issues in parallel"
            )
        
        # Check for low coverage in specific groups
        low_coverage_groups = [
            cg for cg in parsed_data.get("covergroups", [])
            if cg["coverage"] < 40
        ]
        if low_coverage_groups:
            group_names = [cg["name"] for cg in low_coverage_groups[:3]]
            recommendations.append(
                f"Covergroups with <40% coverage: {', '.join(group_names)}. "
                "These may need targeted test development"
            )
        
        # Probability-based recommendations
        if "Low" in closure_prob:
            recommendations.append(
                "Low closure probability detected. Consider reviewing testbench "
                "capabilities and identifying unreachable bins early"
            )
        
        # Quick wins recommendation
        easy_count = sum(1 for s in suggestions if s.get("difficulty") == "easy")
        if easy_count > 5:
            recommendations.append(
                f"{easy_count} easy bins identified. Knock these out first for "
                "quick coverage gains"
            )
        
        # Cross coverage recommendation
        if parsed_data.get("cross_coverage"):
            uncovered_cross = sum(
                len(cc["uncovered"]) 
                for cc in parsed_data["cross_coverage"]
            )
            if uncovered_cross > 5:
                recommendations.append(
                    f"{uncovered_cross} uncovered cross-coverage points. "
                    "These often require coordinated parameter settings"
                )
        
        return recommendations
    
    def _assess_risk(
        self, 
        suggestions: List[Dict[str, Any]], 
        closure_prob: str
    ) -> str:
        """Assess overall risk of coverage closure"""
        
        if "High" in closure_prob:
            return "Low Risk"
        elif "Medium" in closure_prob:
            return "Medium Risk"
        else:
            return "High Risk"
    
    def _identify_quick_wins(
        self, 
        suggestions: List[Dict[str, Any]]
    ) -> List[str]:
        """Identify quick win opportunities"""
        
        quick_wins = [
            s["target_bin"] for s in suggestions
            if s.get("difficulty") == "easy" 
            and len(s.get("dependencies", [])) <= 1
            and s.get("priority_score", 0) > 0.3
        ]
        
        return quick_wins[:5]
    
    def _get_difficulty_breakdown(
        self, 
        suggestions: List[Dict[str, Any]]
    ) -> Dict[str, int]:
        """Get count of suggestions by difficulty"""
        
        breakdown = {"easy": 0, "medium": 0, "hard": 0}
        
        for s in suggestions:
            difficulty = s.get("difficulty", "medium")
            breakdown[difficulty] += 1
        
        return breakdown