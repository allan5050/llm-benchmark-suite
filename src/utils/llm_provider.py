"""
utils/llm_provider.py

LLM Provider utilities for the resume generation agent.
Modified version optimized for resume generation workflows.

Key Features:
- Anthropic Claude integration
- Content compression for large prompts
- Error handling and retries
- Resume-specific optimizations
- Thinking transparency for agentic AI experience
"""

import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
import fitz

from anthropic import AsyncAnthropic, InternalServerError, RateLimitError
import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_log,
    after_log
)

class LLMProvider:
    """
    LLM provider for resume generation with Claude integration.
    
    This provider is optimized for resume generation workflows:
    - Handles large prompts with job descriptions and content
    - Provides retry logic for reliability
    - Includes content compression for token limits
    - Logs requests and responses for debugging
    - Shows thinking process for agentic experience
    """
    
    def __init__(self):
        """Initialize the LLM provider with API configuration."""
        self.logger = logging.getLogger(__name__)
        
        try:
            # Validate required environment variables
            self.api_key = os.getenv('ANTHROPIC_API_KEY')
            if not self.api_key:
                raise ValueError("ANTHROPIC_API_KEY environment variable is required")
                
            self.model = os.getenv('ANTHROPIC_MODEL', 'claude-sonnet-4-20250514')
            
            # Initialize Anthropic client with retry configuration
            self.client = AsyncAnthropic(
                api_key=self.api_key,
                max_retries=3,
                default_headers={
                    "X-Stainless-Lang": "python",
                    "X-Client": "resume-agent"
                }
            )
            
            # Create logging directories
            self.log_dir = Path("logs")
            self.log_dir.mkdir(exist_ok=True)
            (self.log_dir / "requests").mkdir(exist_ok=True)
            (self.log_dir / "responses").mkdir(exist_ok=True)
            
            self.logger.info(f"LLM Provider initialized with model: {self.model}")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize LLM provider: {str(e)}")
            raise
            
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=1, max=30),
        retry=retry_if_exception_type((InternalServerError, RateLimitError, httpx.HTTPStatusError)),
        before=before_log(logging.getLogger(__name__), logging.DEBUG),
        after=after_log(logging.getLogger(__name__), logging.DEBUG)
    )
    async def generate_content(
        self, 
        prompt: str, 
        model: Optional[str] = None,
        max_tokens: int = 8192,
        temperature: float = 0.3,  # This parameter is ignored - always 0.3
        show_thinking: bool = True
    ) -> Any:
        """
        Generate content using Claude with fixed temperature for production consistency.
        
        Args:
            prompt: Text prompt for generation
            model: Optional model override
            max_tokens: Maximum tokens to generate
            temperature: IGNORED - Always uses 0.3 for production consistency
            show_thinking: Whether to show thinking process in terminal
            
        Returns:
            Claude response object
            
        Raises:
            Exception: If generation fails after retries
        """
        try:
            start_time = datetime.now()
            using_model = model or self.model
            
            # Adjust max_tokens based on model limits
            if 'claude-3-sonnet-20240229' in using_model:
                # Claude 3 Sonnet has a 4096 token limit
                if max_tokens > 4096:
                    self.logger.info(f"Adjusting max_tokens from {max_tokens} to 4096 for {using_model}")
                    max_tokens = 4096
                if show_thinking:
                    print(f"⚠️ [LLM] Using older Claude 3 Sonnet model with 4096 token limit")
                    print(f"💡 [LLM] Consider updating ANTHROPIC_MODEL to 'claude-sonnet-4-20250514' for better performance")
            elif 'claude-3-opus' in using_model:
                # Claude 3 Opus also has a 4096 token limit
                if max_tokens > 4096:
                    self.logger.info(f"Adjusting max_tokens from {max_tokens} to 4096 for {using_model}")
                    max_tokens = 4096
            # Claude Sonnet 4 and newer models support 8192+ tokens
            
            # CRITICAL: Always force temperature to 0.3 for production consistency
            # This ensures reliable, predictable output for job applications
            production_temperature = 0.3
            
            if show_thinking:
                print(f"\n🤖 [LLM] Generating content with {using_model}")
                print(f"🤖 [LLM] Temperature: {production_temperature} (fixed for production consistency)")
                if temperature != 0.3:
                    print(f"🤖 [LLM] Note: Requested temperature {temperature} overridden to {production_temperature}")
                print(f"🤖 [LLM] Prompt length: {len(prompt)} characters")
                
            self.logger.info(f"Generating content with {using_model} at temperature {production_temperature}")
            self.logger.debug(f"Prompt length: {len(prompt)} characters")
            
            # Compress prompt if it's very large
            if len(prompt) > 100000:  # 100k characters
                if show_thinking:
                    print(f"🤖 [LLM] Prompt is large, compressing...")
                prompt = self._compress_prompt(prompt)
                if show_thinking:
                    print(f"🤖 [LLM] Compressed prompt to {len(prompt)} characters")
                self.logger.info(f"Compressed prompt to {len(prompt)} characters")
                
            # Prepare request with FIXED temperature
            request_params = {
                "model": using_model,
                "max_tokens": max_tokens,
                "temperature": production_temperature,  # Always 0.3
                "messages": [{
                    "role": "user",
                    "content": [{"type": "text", "text": prompt}]
                }]
            }
            
            # Log request
            request_id = self._log_request(request_params)
            
            if show_thinking:
                print(f"🤖 [LLM] Sending request to Claude API... (ID: {request_id})")
            
            # Make API call using Anthropic's format
            response = await self.client.messages.create(**request_params)
            
            # Log response
            self._log_response(response, request_id)
            
            # Log timing
            duration = (datetime.now() - start_time).total_seconds()
            if show_thinking:
                print(f"🤖 [LLM] Response received in {duration:.2f}s")
            self.logger.info(f"Content generation completed in {duration:.2f}s")
            
            return response
            
        except Exception as e:
            self.logger.error(f"Content generation failed: {str(e)}", exc_info=True)
            if show_thinking:
                print(f"❌ [LLM] Content generation failed: {str(e)}")
            raise
            
    def _compress_prompt(self, prompt: str) -> str:
        """
        Compress prompt content to fit within token limits.
        
        Args:
            prompt: Original prompt text
            
        Returns:
            Compressed prompt text
        """
        try:
            # Simple compression strategies for resume prompts
            compressed = prompt
            
            # Remove excessive whitespace
            import re
            compressed = re.sub(r'\n\s*\n\s*\n', '\n\n', compressed)
            compressed = re.sub(r' {3,}', ' ', compressed)
            
            # Truncate very long sections if needed
            if len(compressed) > 150000:  # Still too long
                # Find job description section and truncate if very long
                job_desc_match = re.search(r'## Job Description.*?(?=##|$)', compressed, re.DOTALL)
                if job_desc_match and len(job_desc_match.group(0)) > 10000:
                    job_desc = job_desc_match.group(0)[:10000] + "\n[Job description truncated for length]"
                    compressed = compressed.replace(job_desc_match.group(0), job_desc)
                    
            return compressed
            
        except Exception as e:
            self.logger.error(f"Prompt compression failed: {str(e)}")
            return prompt  # Return original if compression fails
            
    def _log_request(self, request_params: Dict[str, Any]) -> str:
        """
        Log API request for debugging.
        
        Args:
            request_params: Request parameters
            
        Returns:
            Request ID for correlation
        """
        try:
            timestamp = datetime.now()
            request_id = f"req_{timestamp.strftime('%Y%m%d_%H%M%S')}_{id(request_params) % 10000}"
            
            log_file = self.log_dir / "requests" / f"{request_id}.json"
            
            # Save FULL prompt content, not just preview
            full_prompt = request_params["messages"][0]["content"][0]["text"]
            
            log_data = {
                "request_id": request_id,
                "timestamp": timestamp.isoformat(),
                "model": request_params.get("model"),
                "max_tokens": request_params.get("max_tokens"),
                "temperature": request_params.get("temperature"),
                "prompt_length": len(full_prompt),
                "full_prompt": full_prompt  # Save FULL prompt content
            }
            
            log_file.write_text(json.dumps(log_data, indent=2), encoding='utf-8')
            self.logger.debug(f"Request logged: {request_id}")
            
            return request_id
            
        except Exception as e:
            self.logger.error(f"Failed to log request: {str(e)}")
            return "unknown"
            
    def _log_response(self, response: Any, request_id: str) -> None:
        """
        Log API response for debugging.
        
        Args:
            response: API response object
            request_id: Correlated request ID
        """
        try:
            timestamp = datetime.now()
            
            log_file = self.log_dir / "responses" / f"{request_id}_response.json"
            
            # Extract FULL response text
            response_text = ""
            if hasattr(response, 'content') and response.content:
                if hasattr(response.content[0], 'text'):
                    response_text = response.content[0].text
                    
            log_data = {
                "request_id": request_id,
                "timestamp": timestamp.isoformat(),
                "response_length": len(response_text),
                "usage": getattr(response, 'usage', None).__dict__ if hasattr(response, 'usage') else None,
                "full_response": response_text  # Save FULL response content
            }
            
            log_file.write_text(json.dumps(log_data, indent=2), encoding='utf-8')
            self.logger.debug(f"Response logged for: {request_id}")
            
        except Exception as e:
            self.logger.error(f"Failed to log response: {str(e)}")
    
    async def validate_model(self, provider: str, model_name: str) -> bool:
        """
        Validate that a model exists and is accessible from the specified provider.
        
        Args:
            provider: Model provider (anthropic, openai, google)
            model_name: Name of the model to validate
            
        Returns:
            True if model is valid and accessible, False otherwise
        """
        try:
            if provider == "anthropic":
                # For Anthropic, we can check if the model is in our known list
                # since we don't have a models.list() endpoint in the current implementation
                known_models = [
                    "claude-3-7-sonnet-20250219",
                    "claude-3-5-haiku-20241022", 
                    "claude-sonnet-4-20250514",
                    "claude-opus-4-1-20250805"
                ]
                return model_name in known_models
                
            elif provider == "openai":
                # For OpenAI, we can check if the model is in our known list
                   known_models = [
                       "gpt-4o"
                   ]
                   return model_name in known_models
                
            elif provider == "google":
                # For Google, we can check if the model is in our known list
                known_models = [
                    "gemini-1.5-flash",
                    "gemini-2.5-flash",
                    "gemini-2.5-pro",
                    "gemini-2.5-flash-lite"
                ]
                return model_name in known_models
                
            else:
                self.logger.warning(f"Unknown provider: {provider}")
                return False
                
        except Exception as e:
            self.logger.error(f"Model validation error for {provider}:{model_name}: {str(e)}")
            return False

def get_llm_provider() -> LLMProvider:
    """
    Get configured LLM provider instance.
    
    Returns:
        Configured LLM provider
        
    Raises:
        ValueError: If configuration is invalid
    """
    try:
        return LLMProvider()
    except Exception as e:
        logging.getLogger(__name__).error(f"Failed to get LLM provider: {str(e)}")
        raise ValueError(f"LLM provider initialization failed: {str(e)}")

# Utility functions for content processing
def extract_response_text(response: Any) -> str:
    """
    Extract text content from LLM response.
    
    Args:
        response: LLM response object
        
    Returns:
        Response text content
        
    Raises:
        ValueError: If text extraction fails
    """
    try:
        if hasattr(response, 'content') and isinstance(response.content, list):
            if response.content and hasattr(response.content[0], 'text'):
                return response.content[0].text
        elif isinstance(response, str):
            return response
        elif hasattr(response, 'text'):
            return response.text
        else:
            raise ValueError(f"Unsupported response type: {type(response)}")
            
    except Exception as e:
        logging.getLogger(__name__).error(f"Failed to extract response text: {str(e)}")
        raise ValueError(f"Could not extract text from response: {str(e)}")

def extract_json_from_response(response_text: str) -> Dict[str, Any]:
    """
    Extract JSON content from response text.
    
    Args:
        response_text: Raw response text
        
    Returns:
        Parsed JSON data
        
    Raises:
        ValueError: If JSON extraction fails
    """
    try:
        # Try to find JSON in response
        import re
        
        # Look for JSON code blocks
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            # Look for JSON objects
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
            else:
                raise ValueError("No JSON found in response")
                
        # Parse JSON
        return json.loads(json_str)
        
    except json.JSONDecodeError as e:
        logging.getLogger(__name__).error(f"JSON parsing failed: {str(e)}")
        raise ValueError(f"Invalid JSON in response: {str(e)}")
    except Exception as e:
        logging.getLogger(__name__).error(f"JSON extraction failed: {str(e)}")
        raise ValueError(f"Failed to extract JSON: {str(e)}")