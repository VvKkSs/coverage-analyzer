"""
LLM Agent for Test Suggestion Generation
Integrates with various LLM providers to generate test suggestions
"""

import json
import time
import hashlib
from typing import Dict, List, Any, Optional
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class LLMAgent:
    """Agent for generating test suggestions using LLMs"""
    
    def __init__(self, config):
        self.config = config
        self.cache_dir = Path(".cache")
        self.cache_dir.mkdir(exist_ok=True)
        
        # Initialize provider
        # In my case I am using ollama because it is free and local to use
        # if config.provider == "anthropic":
        #     from anthropic import Anthropic, RateLimitError, APIError
        #     self.client = Anthropic(api_key=config.api_key)
        #     self.model = config.model or "claude-sonnet-4-20250514"
        #     self.RateLimitError = RateLimitError
        #     self.APIError = APIError
        # elif config.provider == "openai":
        #     from openai import OpenAI, RateLimitError, APIError
        #     self.client = OpenAI(api_key=config.api_key)
        #     self.model = config.model or "gpt-4-turbo-preview"
        #     self.RateLimitError = RateLimitError
        #     self.APIError = APIError
        if config.provider == "ollama":
            # For Ollama, we'll use requests
            self.model = config.model or "llama2"
            self.RateLimitError = Exception
            self.APIError = Exception
        else:
            raise ValueError(f"Unsupported provider: {config.provider}")
        
        logger.info(f"Initialized LLM agent with {config.provider} ({self.model})")
    
    def generate_suggestions(self, parsed_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Generate test suggestions for uncovered bins
        
        Args:
            parsed_data: Parsed coverage data
            
        Returns:
            List of test suggestions
        """
        suggestions = []
        
        # Generate suggestions for regular uncovered bins
        for bin_info in parsed_data["uncovered_bins"]:
            suggestion = self._generate_bin_suggestion(bin_info, parsed_data)
            if suggestion:
                suggestions.append(suggestion)
        
        # Generate suggestions for cross coverage
        for cross in parsed_data["cross_coverage"]:
            for uncovered_combo in cross["uncovered"]:
                suggestion = self._generate_cross_suggestion(
                    cross["name"], uncovered_combo, parsed_data
                )
                if suggestion:
                    suggestions.append(suggestion)
        
        logger.info(f"Generated {len(suggestions)} test suggestions")
        return suggestions
    
    def _generate_bin_suggestion(
        self, 
        bin_info: Dict[str, str], 
        parsed_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Generate suggestion for a specific uncovered bin"""
        
        # Check cache first
        cache_key = self._get_cache_key(bin_info)
        if self.config.enable_cache:
            cached = self._get_from_cache(cache_key)
            if cached:
                logger.debug(f"Cache hit for {bin_info['bin']}")
                return cached
        
        # Find related covered bins for context
        covergroup_data = self._find_covergroup(
            parsed_data, bin_info["covergroup"]
        )
        
        # Construct prompt
        prompt = self._construct_bin_prompt(bin_info, covergroup_data, parsed_data)
        
        # Call LLM with retry logic
        try:
            response = self._call_llm_with_retry(prompt)
            suggestion = self._parse_llm_response(response, bin_info)
            
            # Cache the result
            if self.config.enable_cache and suggestion:
                self._save_to_cache(cache_key, suggestion)
            
            return suggestion
            
        except Exception as e:
            logger.error(f"Error generating suggestion for {bin_info['bin']}: {e}")
            # Return a fallback suggestion
            return self._generate_fallback_suggestion(bin_info)
    
    def _generate_cross_suggestion(
        self, 
        cross_name: str, 
        uncovered_combo: str, 
        parsed_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Generate suggestion for cross coverage"""
        
        bin_info = {
            "covergroup": "cross_coverage",
            "coverpoint": cross_name,
            "bin": uncovered_combo
        }
        
        cache_key = self._get_cache_key(bin_info)
        if self.config.enable_cache:
            cached = self._get_from_cache(cache_key)
            if cached:
                return cached
        
        prompt = self._construct_cross_prompt(cross_name, uncovered_combo, parsed_data)
        
        try:
            response = self._call_llm_with_retry(prompt)
            suggestion = self._parse_llm_response(response, bin_info)
            
            if self.config.enable_cache and suggestion:
                self._save_to_cache(cache_key, suggestion)
            
            return suggestion
            
        except Exception as e:
            logger.error(f"Error generating cross suggestion for {uncovered_combo}: {e}")
            return self._generate_fallback_suggestion(bin_info)
    
    def _construct_bin_prompt(
        self, 
        bin_info: Dict[str, str], 
        covergroup_data: Optional[Dict], 
        parsed_data: Dict[str, Any]
    ) -> str:
        """Construct prompt for bin suggestion"""
        
        # Get covered bins in same coverpoint for context
        covered_bins = []
        if covergroup_data:
            for cp in covergroup_data.get("coverpoints", []):
                if cp["name"] == bin_info["coverpoint"]:
                    covered_bins = [
                        b["name"] for b in cp["bins"] if b["covered"]
                    ]
        
        prompt = f"""You are an expert verification engineer specializing in functional coverage closure for chip designs.

Design: {parsed_data['design']}
Current Overall Coverage: {parsed_data['overall_coverage']}%

UNCOVERED BIN TO TARGET:
Covergroup: {bin_info['covergroup']}
Coverpoint: {bin_info['coverpoint']}
Bin: {bin_info['bin']}

CONTEXT - Related bins that ARE covered:
{', '.join(covered_bins) if covered_bins else 'None'}

TASK: Generate a specific, actionable test scenario to cover this bin.

Respond with a JSON object with the following structure:
{{
    "target_bin": "{bin_info['covergroup']}.{bin_info['coverpoint']}.{bin_info['bin']}",
    "priority": "high|medium|low",
    "difficulty": "easy|medium|hard",
    "suggestion": "Detailed test scenario description",
    "test_outline": [
        "Step 1: ...",
        "Step 2: ...",
        "Step 3: ...",
        "Step 4: ..."
    ],
    "dependencies": ["dependency1", "dependency2"],
    "reasoning": "Why this bin is uncovered and how to cover it"
}}

GUIDELINES:
1. Be specific about configuration values, addresses, and parameters
2. Consider why similar bins are covered but this one isn't
3. Identify any testbench limitations or dependencies
4. Provide concrete steps, not vague suggestions
5. Consider difficulty realistically

Respond ONLY with valid JSON, no additional text."""
        
        return prompt
    
    def _construct_cross_prompt(
        self, 
        cross_name: str, 
        uncovered_combo: str, 
        parsed_data: Dict[str, Any]
    ) -> str:
        """Construct prompt for cross coverage suggestion"""
        
        prompt = f"""You are an expert verification engineer specializing in functional coverage closure for chip designs.

Design: {parsed_data['design']}
Current Overall Coverage: {parsed_data['overall_coverage']}%

UNCOVERED CROSS COVERAGE:
Cross Coverage Name: {cross_name}
Uncovered Combination: {uncovered_combo}

TASK: Generate a specific test scenario to cover this cross-coverage combination.

Respond with a JSON object with the following structure:
{{
    "target_bin": "{cross_name}.{uncovered_combo}",
    "priority": "high|medium|low",
    "difficulty": "easy|medium|hard",
    "suggestion": "Detailed test scenario description",
    "test_outline": [
        "Step 1: ...",
        "Step 2: ...",
        "Step 3: ...",
        "Step 4: ..."
    ],
    "dependencies": ["dependency1", "dependency2"],
    "reasoning": "Why this combination hasn't been hit and how to hit it"
}}

GUIDELINES:
1. Cross coverage requires simultaneous conditions - be explicit about both
2. Consider parameter interactions and dependencies
3. Provide specific configuration values
4. Identify any ordering or timing requirements

Respond ONLY with valid JSON, no additional text."""
        
        return prompt
    
    def _call_llm_with_retry(self, prompt: str, max_retries: int = 3) -> str:
        """Call LLM with retry logic and rate limiting"""
        
        for attempt in range(max_retries):
            try:
                if self.config.provider == "anthropic":
                    response = self.client.messages.create(
                        model=self.model,
                        max_tokens=2000,
                        messages=[{"role": "user", "content": prompt}]
                    )
                    return response.content[0].text
                    
                elif self.config.provider == "openai":
                    response = self.client.chat.completions.create(
                        model=self.model,
                        messages=[{"role": "user", "content": prompt}],
                        response_format={"type": "json_object"}
                    )
                    return response.choices[0].message.content
                    
                elif self.config.provider == "ollama":
                    import requests
                    response = requests.post(
                        "http://localhost:11434/api/generate",
                        json={
                            "model": self.model,
                            "prompt": prompt,
                            "stream": False
                        }
                    )
                    response.raise_for_status()
                    return response.json()["response"]
                    
            except self.RateLimitError:
                wait_time = 2 ** attempt
                logger.warning(f"Rate limit hit, waiting {wait_time}s...")
                time.sleep(wait_time)
            except self.APIError as e:
                logger.error(f"API error on attempt {attempt + 1}: {e}")
                if attempt == max_retries - 1:
                    raise
                time.sleep(1)
            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                raise
        
        raise Exception("Max retries exceeded")
    
    def _parse_llm_response(
        self, 
        response: str, 
        bin_info: Dict[str, str]
    ) -> Optional[Dict[str, Any]]:
        """Parse LLM response into structured suggestion"""
        try:
            # Extract JSON from response (handle markdown code blocks)
            json_str = response.strip()
            if json_str.startswith("```json"):
                json_str = json_str[7:]
            if json_str.startswith("```"):
                json_str = json_str[3:]
            if json_str.endswith("```"):
                json_str = json_str[:-3]
            json_str = json_str.strip()
            
            suggestion = json.loads(json_str)
            
            # Validate required fields
            required = ["target_bin", "priority", "difficulty", "suggestion", 
                       "test_outline", "reasoning"]
            for field in required:
                if field not in suggestion:
                    logger.warning(f"Missing field {field} in LLM response")
                    return None
            
            # Ensure dependencies field exists
            if "dependencies" not in suggestion:
                suggestion["dependencies"] = []
            
            return suggestion
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            logger.debug(f"Response was: {response[:200]}")
            return None
    
    def _generate_fallback_suggestion(
        self, 
        bin_info: Dict[str, str]
    ) -> Dict[str, Any]:
        """Generate a basic fallback suggestion when LLM fails"""
        return {
            "target_bin": f"{bin_info['covergroup']}.{bin_info['coverpoint']}.{bin_info['bin']}",
            "priority": "medium",
            "difficulty": "medium",
            "suggestion": f"Create a test that specifically targets {bin_info['bin']} in {bin_info['coverpoint']}. "
                         f"Analyze why this bin hasn't been covered and configure the testbench accordingly.",
            "test_outline": [
                f"1. Identify the conditions required for {bin_info['bin']}",
                "2. Configure the DUT to meet those conditions",
                "3. Execute the test",
                "4. Verify coverage is hit"
            ],
            "dependencies": ["Testbench supports required configuration"],
            "reasoning": "Fallback suggestion generated due to LLM unavailability",
            "is_fallback": True
        }
    
    def _find_covergroup(
        self, 
        parsed_data: Dict[str, Any], 
        cg_name: str
    ) -> Optional[Dict]:
        """Find covergroup by name"""
        for cg in parsed_data["covergroups"]:
            if cg["name"] == cg_name:
                return cg
        return None
    
    def _get_cache_key(self, bin_info: Dict[str, str]) -> str:
        """Generate cache key for a bin"""
        key_str = f"{bin_info['covergroup']}_{bin_info['coverpoint']}_{bin_info['bin']}"
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def _get_from_cache(self, cache_key: str) -> Optional[Dict]:
        """Retrieve suggestion from cache"""
        cache_file = self.cache_dir / f"{cache_key}.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Error reading cache: {e}")
        return None
    
    def _save_to_cache(self, cache_key: str, suggestion: Dict):
        """Save suggestion to cache"""
        cache_file = self.cache_dir / f"{cache_key}.json"
        try:
            with open(cache_file, 'w') as f:
                json.dump(suggestion, f, indent=2)
        except Exception as e:
            logger.warning(f"Error saving to cache: {e}")