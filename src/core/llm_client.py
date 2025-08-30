"""
src/core/llm_client.py

Unified LLM client supporting multiple providers (Anthropic, OpenAI, Google).
Provides a consistent interface for all LLM operations with proper error handling.
"""

import asyncio
import base64
import json
import logging
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Any, Optional, Union, List, Tuple
from PIL import Image
import io
import traceback
from datetime import datetime
import concurrent.futures

from anthropic import AsyncAnthropic
from openai import AsyncOpenAI
import google.generativeai as genai

from config.settings import settings
from config.models import ModelProvider, ExtractionResult, TaskStatus
from src.utils.prompt_utils import get_response_text, save_llm_response, process_llm_response


logger = logging.getLogger(__name__)


class BaseLLMClient(ABC):
    """Abstract base class for LLM clients."""
    
    def __init__(self, api_key: str, provider: ModelProvider):
        """
        Initialize base LLM client.
        
        Args:
            api_key: API key for the provider
            provider: Model provider enum
        """
        self.api_key = api_key
        self.provider = provider
        self.logger = logging.getLogger(f"{__name__}.{provider.value}")
        
    def _save_llm_logs(
        self, 
        request_data: Dict[str, Any], 
        response_data: Dict[str, Any], 
        run_directory: Optional[str] = None
    ) -> Optional[Tuple[Path, Optional[Path]]]:
        """
        Save LLM request and response logs using existing prompt_utils infrastructure.
        
        Args:
            request_data: Request information including prompt, model, etc.
            response_data: Response information including extracted text, errors, etc.
            run_directory: Optional directory to save logs to
            
        Returns:
            Optional tuple of (response_file, error_file) paths
        """
        try:
            if not run_directory:
                return None
                
            # Create a unique batch number for this request
            batch_num = int(time.time() * 1000) % 10000
            
            # Create comprehensive log entry
            log_entry = {
                "request": request_data,
                "response": response_data,
                "provider": self.provider.value,
                "timestamp": datetime.now().isoformat()
            }
            
            # Convert to JSON string for save_llm_response
            log_text = json.dumps(log_entry, indent=2, ensure_ascii=False)
            
            # Use existing save_llm_response utility
            return save_llm_response(
                response_text=log_text,
                batch_num=batch_num,
                log_root=Path(run_directory),
                timestamp=datetime.now().strftime("%Y%m%d_%H%M%S")
            )
            
        except Exception as e:
            self.logger.warning(f"Failed to save LLM logs: {e}")
            return None
        
    @abstractmethod
    async def extract_text(
        self,
        image_path: str,
        model_name: str,
        prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.3,
        run_directory: Optional[str] = None
    ) -> ExtractionResult:
        """
        Extract text from an image.
        
        Args:
            image_path: Path to the image file
            model_name: Name of the model to use
            prompt: Extraction prompt
            max_tokens: Maximum tokens for response
            temperature: Generation temperature
            
        Returns:
            ExtractionResult object with extracted text
        """
        pass
    
    def encode_image(self, image_path: str) -> str:
        """
        Encode image to base64 string.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Base64 encoded string
        """
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
    
    def get_image_format(self, image_path: str) -> str:
        """Get image MIME type."""
        ext = Path(image_path).suffix.lower()
        mime_types = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.bmp': 'image/bmp',
            '.tiff': 'image/tiff'
        }
        return mime_types.get(ext, 'image/png')


class AnthropicClient(BaseLLMClient):
    """Anthropic Claude client implementation."""
    
    def __init__(self, api_key: str):
        """Initialize Anthropic client."""
        super().__init__(api_key, ModelProvider.ANTHROPIC)
        self.client = AsyncAnthropic(api_key=api_key)
        
    async def extract_text(
        self,
        image_path: str,
        model_name: str,
        prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.3,
        run_directory: Optional[str] = None
    ) -> ExtractionResult:
        """Extract text using Claude models."""
        start_time = time.time()
        request_id = f"anthropic_{model_name}_{int(start_time)}"
        
        try:
            # Encode image
            base64_image = self.encode_image(image_path)
            mime_type = self.get_image_format(image_path)
            
            # Create message with image
            messages = [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": mime_type,
                                "data": base64_image
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ]
            
            # Make API call
            self.logger.info(f"Calling Claude {model_name} for {image_path}")
            response = await self.client.messages.create(
                model=model_name,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=messages
            )
            
            # Extract text from response
            extracted_text = response.content[0].text
            processing_time = time.time() - start_time
            
            # Try to parse as JSON if applicable
            structured_data = None
            try:
                structured_data = json.loads(extracted_text)
            except json.JSONDecodeError:
                pass
            
            return ExtractionResult(
                request_id=request_id,
                image_path=image_path,
                model_name=model_name,
                provider=self.provider,
                extracted_text=extracted_text,
                structured_data=structured_data,
                processing_time=processing_time,
                token_count=response.usage.output_tokens if hasattr(response, 'usage') else None,
                status=TaskStatus.COMPLETED
            )
            
        except Exception as e:
            self.logger.error(f"Anthropic extraction failed: {str(e)}")
            return ExtractionResult(
                request_id=request_id,
                image_path=image_path,
                model_name=model_name,
                provider=self.provider,
                extracted_text="",
                processing_time=time.time() - start_time,
                error=str(e),
                status=TaskStatus.FAILED
            )


class OpenAIClient(BaseLLMClient):
    """OpenAI GPT client implementation."""
    
    def __init__(self, api_key: str):
        """Initialize OpenAI client."""
        super().__init__(api_key, ModelProvider.OPENAI)
        self.client = AsyncOpenAI(api_key=api_key)
        
    async def extract_text(
        self,
        image_path: str,
        model_name: str,
        prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.3,
        run_directory: Optional[str] = None
    ) -> ExtractionResult:
        """Extract text using OpenAI models."""
        start_time = time.time()
        request_id = f"openai_{model_name}_{int(start_time)}"
        
        try:
            # Encode image
            base64_image = self.encode_image(image_path)
            mime_type = self.get_image_format(image_path)
            
            # Create message with image
            messages = [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{base64_image}"
                            }
                        }
                    ]
                }
            ]
            
            # Make API call
            self.logger.info(f"Calling {model_name} for {image_path}")
            response = await self.client.chat.completions.create(
                model=model_name,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            # Extract text from response
            extracted_text = response.choices[0].message.content
            processing_time = time.time() - start_time
            
            # Try to parse as JSON if applicable
            structured_data = None
            try:
                structured_data = json.loads(extracted_text)
            except json.JSONDecodeError:
                pass
            
            return ExtractionResult(
                request_id=request_id,
                image_path=image_path,
                model_name=model_name,
                provider=self.provider,
                extracted_text=extracted_text,
                structured_data=structured_data,
                processing_time=processing_time,
                token_count=response.usage.completion_tokens if response.usage else None,
                status=TaskStatus.COMPLETED
            )
            
        except Exception as e:
            self.logger.error(f"OpenAI extraction failed: {str(e)}")
            return ExtractionResult(
                request_id=request_id,
                image_path=image_path,
                model_name=model_name,
                provider=self.provider,
                extracted_text="",
                processing_time=time.time() - start_time,
                error=str(e),
                status=TaskStatus.FAILED
            )


class GoogleClient(BaseLLMClient):
    """Google Gemini client implementation."""
    
    def __init__(self, api_key: str):
        """Initialize Google client."""
        super().__init__(api_key, ModelProvider.GOOGLE)
        genai.configure(api_key=api_key)
        self._models_cache = {}
        
    async def extract_text(
        self,
        image_path: str,
        model_name: str,
        prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.3,
        run_directory: Optional[str] = None
    ) -> ExtractionResult:
        """Extract text using Gemini models."""
        start_time = time.time()
        request_id = f"google_{model_name}_{int(start_time)}"
        
        # Prepare request data for logging
        request_data = {
            "request_id": request_id,
            "image_path": image_path,
            "model_name": model_name,
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "timestamp": datetime.now().isoformat()
        }
        
        # Initialize response data for error handling
        response_data = {
            "request_id": request_id,
            "processing_time": 0
        }
        
        try:
            # Load image
            image = Image.open(image_path)
            
            # Initialize model (cache models to avoid repeated initialization)
            if model_name not in self._models_cache:
                self._models_cache[model_name] = genai.GenerativeModel(model_name)
            model = self._models_cache[model_name]
            
            # Log the request details
            self.logger.info(f"Calling Gemini {model_name} for {image_path}")
            self.logger.debug(f"Request details: model={model_name}, max_tokens={max_tokens}, temperature={temperature}")
            
            # Generate content - wrap in try-catch to handle event loop issues
            try:
                response = await model.generate_content_async(
                    [prompt, image],
                    generation_config=genai.types.GenerationConfig(
                        max_output_tokens=max_tokens,
                        temperature=temperature
                    )
                )
            except RuntimeError as e:
                if "Event loop is closed" in str(e):
                    # Fall back to synchronous call and run in thread pool
                    self.logger.warning(f"Event loop issue detected, falling back to sync call: {e}")
                    
                    def sync_generate():
                        return model.generate_content(
                            [prompt, image],
                            generation_config=genai.types.GenerationConfig(
                                max_output_tokens=max_tokens,
                                temperature=temperature
                            )
                        )
                    
                    # Run sync call in thread pool executor
                    loop = asyncio.get_event_loop()
                    with concurrent.futures.ThreadPoolExecutor() as executor:
                        response = await loop.run_in_executor(executor, sync_generate)
                else:
                    raise
            
            # Log response details for debugging
            self.logger.debug(f"Gemini response received: {type(response)}")
            self.logger.debug(f"Response candidates: {len(response.candidates) if response.candidates else 0}")
            
            # Initialize response data for logging
            response_data = {
                "request_id": request_id,
                "response_type": str(type(response)),
                "candidates_count": len(response.candidates) if response.candidates else 0,
                "processing_time": time.time() - start_time
            }
            
            # Check for safety filter blocks
            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                self.logger.debug(f"Safety ratings: {candidate.safety_ratings}")
                
                # Add safety ratings to response data
                response_data["safety_ratings"] = [
                    {"category": str(rating.category), "probability": str(rating.probability)}
                    for rating in candidate.safety_ratings
                ] if candidate.safety_ratings else []
                
                # Check if response was blocked by safety filters
                if candidate.safety_ratings:
                    blocked_categories = []
                    for rating in candidate.safety_ratings:
                        if rating.probability in ['HIGH', 'BLOCKED']:
                            blocked_categories.append(f"{rating.category}: {rating.probability}")
                    
                    if blocked_categories:
                        error_msg = f"Content blocked by safety filters: {', '.join(blocked_categories)}"
                        self.logger.warning(error_msg)
                        
                        # Update response data with error
                        response_data.update({
                            "status": "FAILED", 
                            "error": error_msg,
                            "blocked_categories": blocked_categories
                        })
                        
                        # Save logs using existing infrastructure
                        self._save_llm_logs(request_data, response_data, run_directory)
                        
                        return ExtractionResult(
                            request_id=request_id,
                            image_path=image_path,
                            model_name=model_name,
                            provider=self.provider,
                            extracted_text="",
                            processing_time=time.time() - start_time,
                            error=error_msg,
                            status=TaskStatus.FAILED
                        )
                
                # Check if response has valid content - handle Gemini response directly
                try:
                    # Extract text directly from Gemini response structure
                    extracted_text = ""
                    
                    if hasattr(candidate, 'content') and candidate.content:
                        if hasattr(candidate.content, 'parts'):
                            # Handle multi-part content
                            for part in candidate.content.parts:
                                if hasattr(part, 'text') and part.text:
                                    extracted_text += part.text
                        elif hasattr(candidate.content, 'text'):
                            # Handle direct text content
                            extracted_text = candidate.content.text
                    
                    # Fallback: check if candidate has text directly
                    if not extracted_text and hasattr(candidate, 'text'):
                        extracted_text = candidate.text
                    
                    if not extracted_text:
                        error_msg = "No text content found in response"
                        self.logger.warning(error_msg)
                        
                        # Update response data with error
                        response_data.update({"status": "FAILED", "error": error_msg})
                        self._save_llm_logs(request_data, response_data, run_directory)
                        
                        return ExtractionResult(
                            request_id=request_id,
                            image_path=image_path,
                            model_name=model_name,
                            provider=self.provider,
                            extracted_text="",
                            processing_time=time.time() - start_time,
                            error=error_msg,
                            status=TaskStatus.FAILED
                        )
                        
                except Exception as extract_error:
                    error_msg = f"Failed to extract text from response: {str(extract_error)}"
                    self.logger.warning(error_msg)
                    
                    # Update response data with error
                    response_data.update({
                        "status": "FAILED", 
                        "error": error_msg,
                        "extract_error_details": str(extract_error)
                    })
                    self._save_llm_logs(request_data, response_data, run_directory)
                    
                    return ExtractionResult(
                        request_id=request_id,
                        image_path=image_path,
                        model_name=model_name,
                        provider=self.provider,
                        extracted_text="",
                        processing_time=time.time() - start_time,
                        error=error_msg,
                        status=TaskStatus.FAILED
                    )
                
            else:
                error_msg = "No response candidates returned from Gemini"
                self.logger.warning(error_msg)
                
                # Update response data with error
                response_data.update({"status": "FAILED", "error": error_msg})
                self._save_llm_logs(request_data, response_data, run_directory)
                
                return ExtractionResult(
                    request_id=request_id,
                    image_path=image_path,
                    model_name=model_name,
                    provider=self.provider,
                    extracted_text="",
                    processing_time=time.time() - start_time,
                    error=error_msg,
                    status=TaskStatus.FAILED
                )
            
            processing_time = time.time() - start_time
            
            # Log successful extraction
            self.logger.debug(f"Successfully extracted {len(extracted_text)} characters from {image_path}")
            
            # Try to parse as JSON if applicable
            structured_data = None
            try:
                structured_data = json.loads(extracted_text)
            except json.JSONDecodeError:
                pass
            
            # Update response data for successful extraction
            response_data.update({
                "status": "COMPLETED",
                "extracted_text": extracted_text,
                "text_length": len(extracted_text),
                "structured_data_available": structured_data is not None,
                "processing_time": processing_time
            })
            
            # Save logs using existing infrastructure
            self._save_llm_logs(request_data, response_data, run_directory)
            
            return ExtractionResult(
                request_id=request_id,
                image_path=image_path,
                model_name=model_name,
                provider=self.provider,
                extracted_text=extracted_text,
                structured_data=structured_data,
                processing_time=processing_time,
                status=TaskStatus.COMPLETED
            )
            
        except Exception as e:
            # Determine error type for better handling
            error_type = type(e).__name__
            raw_error = str(e)
            
            # Check for specific Google API errors
            if "Event loop is closed" in raw_error:
                error_msg = f"Google API event loop error (likely concurrency issue): {raw_error}"
            elif "QUOTA_EXCEEDED" in raw_error or "quota" in raw_error.lower():
                error_msg = f"Google API quota exceeded: {raw_error}"
            elif "INVALID_ARGUMENT" in raw_error:
                error_msg = f"Google API invalid argument: {raw_error}"
            elif "PERMISSION_DENIED" in raw_error:
                error_msg = f"Google API permission denied: {raw_error}"
            else:
                error_msg = f"Google extraction failed ({error_type}): {raw_error}"
            
            self.logger.error(error_msg)
            self.logger.debug(f"Full error details: {traceback.format_exc()}")
            
            # Update response data with error details
            response_data.update({
                "status": "FAILED",
                "error": error_msg,
                "exception_type": error_type,
                "raw_error": raw_error,
                "traceback": traceback.format_exc(),
                "processing_time": time.time() - start_time
            })
            
            # Save logs using existing infrastructure
            self._save_llm_logs(request_data, response_data, run_directory)
            
            return ExtractionResult(
                request_id=request_id,
                image_path=image_path,
                model_name=model_name,
                provider=self.provider,
                extracted_text="",
                processing_time=time.time() - start_time,
                error=error_msg,
                status=TaskStatus.FAILED
            )


class UnifiedLLMClient:
    """
    Unified client that manages all LLM providers.
    Provides a single interface for multi-provider operations.
    """
    
    def __init__(self):
        """Initialize unified client with all configured providers."""
        self.clients: Dict[ModelProvider, BaseLLMClient] = {}
        self.logger = logging.getLogger(__name__)
        
        # Initialize Anthropic client
        if settings.llm.anthropic_api_key:
            self.clients[ModelProvider.ANTHROPIC] = AnthropicClient(
                settings.llm.anthropic_api_key
            )
            self.logger.info("Initialized Anthropic client")
        
        # Initialize OpenAI client  
        if settings.llm.openai_api_key:
            self.clients[ModelProvider.OPENAI] = OpenAIClient(
                settings.llm.openai_api_key
            )
            self.logger.info("Initialized OpenAI client")
        
        # Initialize Google client
        if settings.llm.google_api_key:
            self.clients[ModelProvider.GOOGLE] = GoogleClient(
                settings.llm.google_api_key
            )
            self.logger.info("Initialized Google client")
        
        if not self.clients:
            raise ValueError(
                "No LLM providers configured. Please set at least one API key in .env file."
            )
    
    async def extract_text(
        self,
        image_path: str,
        model_name: str,
        provider: Union[ModelProvider, str],
        prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.3,
        run_directory: Optional[str] = None
    ) -> ExtractionResult:
        """
        Extract text from image using specified model and provider.
        
        Args:
            image_path: Path to the image file
            model_name: Name of the model to use
            provider: Model provider (enum or string)
            prompt: Extraction prompt
            max_tokens: Maximum tokens for response
            temperature: Generation temperature
            
        Returns:
            ExtractionResult with extracted text
        """
        # Convert string to enum if needed
        if isinstance(provider, str):
            provider = ModelProvider(provider)
        
        # Check if provider is available
        if provider not in self.clients:
            raise ValueError(f"Provider {provider.value} not configured")
        
        # Get client and extract
        client = self.clients[provider]
        return await client.extract_text(
            image_path=image_path,
            model_name=model_name,
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            run_directory=run_directory
        )
    
    def get_available_models(self) -> Dict[str, List[str]]:
        """Get all available models by provider."""
        return settings.get_available_models()
    
    def is_provider_available(self, provider: Union[ModelProvider, str]) -> bool:
        """Check if a provider is available."""
        if isinstance(provider, str):
            provider = ModelProvider(provider)
        return provider in self.clients