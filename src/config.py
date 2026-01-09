"""
src/config.py - Configuration Management
"""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class Config:
    """Configuration for the coverage analyzer"""
    
    api_key: Optional[str] = None
    provider: str = "anthropic"  # anthropic, openai, ollama
    model: Optional[str] = None
    enable_cache: bool = True
    rate_limit_delay: float = 1.0  # seconds between requests
    max_retries: int = 3
    
    def __post_init__(self):
        """Validate and set defaults after initialization"""
        
        # Try to get API key from environment if not provided
        if not self.api_key:
            if self.provider == "anthropic":
                self.api_key = os.getenv("ANTHROPIC_API_KEY")
            elif self.provider == "openai":
                self.api_key = os.getenv("OPENAI_API_KEY")
        
        # Validate API key for non-local providers
        if self.provider in ["anthropic", "openai"] and not self.api_key:
            raise ValueError(
                f"API key required for {self.provider}. "
                f"Set {self.provider.upper()}_API_KEY environment variable "
                f"or pass --api-key argument"
            )
        
        # Set default models if not specified
        if not self.model:
            if self.provider == "anthropic":
                self.model = "claude-sonnet-4-20250514"
            elif self.provider == "openai":
                self.model = "gpt-4-turbo-preview"
            elif self.provider == "ollama":
                self.model = "llama2"