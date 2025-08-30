"""
src/evaluation/judge.py

LLM-as-judge implementation for holistic evaluation of extraction quality.
Uses a powerful LLM to evaluate extraction results against ground truth.
"""

import json
import logging
from typing import Dict, Any, Optional, List
from tenacity import retry, stop_after_attempt, wait_exponential

from config.settings import settings
from config.models import LLMJudgeRequest, LLMJudgeResponse, ModelProvider
from src.core.llm_client import UnifiedLLMClient
from src.utils.prompt_utils import process_llm_response

logger = logging.getLogger(__name__)


class LLMJudge:
    """
    LLM-based judge for evaluating extraction quality.
    Provides nuanced evaluation beyond simple metrics.
    """
    
    def __init__(self, client: Optional[UnifiedLLMClient] = None):
        """
        Initialize LLM Judge.
        
        Args:
            client: Optional LLM client, creates new if not provided
        """
        self.client = client or UnifiedLLMClient()
        self.judge_model = settings.evaluation.judge_model
        self.logger = logging.getLogger(__name__)
        
        # Determine provider for judge model
        self.judge_provider = self._determine_provider(self.judge_model)
        
    def _determine_provider(self, model_name: str) -> ModelProvider:
        """Determine provider from model name."""
        if "claude" in model_name.lower():
            return ModelProvider.ANTHROPIC
        elif "gpt" in model_name.lower():
            return ModelProvider.OPENAI
        elif "gemini" in model_name.lower():
            return ModelProvider.GOOGLE
        else:
            # Default to first available provider
            available = self.client.get_available_models()
            if available:
                from src.utils.safe_get import safe_get
                first_key = safe_get(list(available.keys()), 0)
                if first_key:
                    return ModelProvider(first_key)
            raise ValueError("No LLM provider available for judge")
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def evaluate(
        self,
        extracted_text: str,
        ground_truth: str,
        image_context: Optional[str] = None,
        custom_criteria: Optional[Dict[str, str]] = None
    ) -> LLMJudgeResponse:
        """
        Evaluate extraction quality using LLM judge.
        
        Args:
            extracted_text: Text extracted by the model
            ground_truth: Ground truth text
            image_context: Optional context about the image type
            custom_criteria: Optional custom evaluation criteria
            
        Returns:
            LLMJudgeResponse with scores and reasoning
        """
        # Prepare evaluation criteria
        criteria = custom_criteria or {
            "accuracy": "How accurately does the extraction match the ground truth in terms of content?",
            "completeness": "Are all important elements from the ground truth captured?",
            "format": "Is the spatial structure, layout, and formatting preserved?",
            "readability": "Is the extracted text readable and coherent?",
            "numbers": "Are numerical values (prices, dates, quantities) extracted correctly?",
            "key_terms": "Are important terms, names, and identifiers captured accurately?"
        }
        
        # Build evaluation prompt
        prompt = self._build_evaluation_prompt(
            extracted_text,
            ground_truth,
            criteria,
            image_context
        )
        
        try:
            # Make judge call with structured output request
            self.logger.info(f"Calling judge model: {self.judge_model}")
            
            # Create a simple image to satisfy the API requirement
            # We'll just pass the prompt as text since we're evaluating text
            import tempfile
            from PIL import Image
            import numpy as np
            
            # Create a minimal dummy image
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                img = Image.fromarray(np.zeros((100, 100, 3), dtype=np.uint8))
                img.save(tmp.name)
                tmp_path = tmp.name
            
            result = await self.client.extract_text(
                image_path=tmp_path,
                model_name=self.judge_model,
                provider=self.judge_provider,
                prompt=prompt,
                max_tokens=settings.evaluation.judge_max_tokens,
                temperature=settings.evaluation.judge_temperature
            )
            
            # Clean up temp file
            import os
            os.unlink(tmp_path)
            
            # Parse response using robust parsing
            response = self._parse_judge_response(result.extracted_text)
            
            return response
            
        except Exception as e:
            self.logger.error(f"Judge evaluation failed: {str(e)}")
            # Return default scores on failure
            return LLMJudgeResponse(
                overall_score=50.0,
                criteria_scores={k: 50.0 for k in criteria.keys()},
                reasoning="Evaluation failed - using default scores",
                suggestions=["Unable to evaluate - please check logs"]
            )
    
    def _build_evaluation_prompt(
        self,
        extracted: str,
        ground_truth: str,
        criteria: Dict[str, str],
        context: Optional[str] = None
    ) -> str:
        """
        Build comprehensive evaluation prompt for the judge.
        
        Args:
            extracted: Extracted text to evaluate
            ground_truth: Ground truth text
            criteria: Evaluation criteria
            context: Optional context about the image
            
        Returns:
            Formatted prompt string
        """
        prompt = f"""You are an expert evaluator analyzing text extraction quality from document images.
You will compare extracted text against reference text and provide objective scoring.

IMPORTANT: The extracted text was produced by an automated system. You do not know which system or model produced it, so remain completely unbiased.

{f'Context: {context}' if context else ''}

REFERENCE TEXT (Gold Standard):
```
{ground_truth}
```

EXTRACTED TEXT (To Evaluate):
```
{extracted}
```

EVALUATION CRITERIA:
"""
        for criterion, description in criteria.items():
            prompt += f"\n- {criterion}: {description}"
        
        prompt += """

INSTRUCTIONS:
1. Evaluate the extracted text against each criterion
2. Provide a score from 0-100 for each criterion
3. Calculate an overall score (0-100) based on all criteria
4. Provide detailed reasoning for your scores in a STRUCTURED format
5. Suggest specific improvements if applicable

SCORING SCALE:
- 95-100: Perfect or near-perfect (≤1 trivial error)
- 85-94: Excellent (2-3 minor errors, all critical content correct)
- 75-84: Good (several minor errors OR 1 moderate error)
- 60-74: Fair (multiple errors but key information preserved)
- 40-59: Poor (significant errors, missing important content)
- 20-39: Very Poor (major content missing/wrong)
- 0-19: Failed (mostly unusable)

CRITICAL SCORING RULES:
✓ Numbers & Amounts: ANY error in prices, totals, dates, IDs = -15 to -25 points
✓ Key Information: Missing company names, addresses, critical identifiers = -20 points
✓ Structure: Completely wrong layout/formatting = -10 to -15 points
✓ Minor Differences: Small spacing, capitalization differences = -1 to -3 points
✓ Completeness: Missing sections or truncated content = -10 to -20 points

Be precise: Score exactly what you observe, not what seems "reasonable."

Respond in JSON format with structured reasoning for each criterion:
{
    "overall_score": <float between 0-100>,
    "criteria_scores": {
        "accuracy": <float between 0-100>,
        "completeness": <float between 0-100>,
        "format": <float between 0-100>,
        "readability": <float between 0-100>,
        "numbers": <float between 0-100>,
        "key_terms": <float between 0-100>
    },
    "reasoning": {
        "accuracy": "<detailed assessment of content accuracy>",
        "completeness": "<detailed assessment of completeness>",
        "format": "<detailed assessment of format and structure>",
        "readability": "<detailed assessment of readability>",
        "numbers": "<detailed assessment of numerical accuracy>",
        "key_terms": "<detailed assessment of key terms and identifiers>",
        "overall": "<overall assessment summary>"
    },
    "suggestions": ["<improvement suggestion 1>", "<improvement suggestion 2>", ...]
}

CRITICAL: You must provide reasoning for each criterion in the structured format above.
Ensure your response is valid JSON only, with no additional text."""
        
        return prompt
    
    def _format_structured_reasoning(self, reasoning_data: Dict[str, str]) -> str:
        """
        Convert structured reasoning dict to formatted text with categories.
        
        Args:
            reasoning_data: Dict with reasoning for each criterion
            
        Returns:
            Formatted reasoning text with clear category headers
        """
        from src.utils.safe_get import safe_get
        
        # Define the mapping of criteria to display format
        criteria_mapping = {
            'accuracy': 'ACCURACY',
            'completeness': 'COMPLETENESS', 
            'format': 'FORMAT',
            'readability': 'READABILITY',
            'numbers': 'NUMBERS',
            'key_terms': 'KEY_TERMS'
        }
        
        formatted_parts = []
        
        # Add overall assessment first if available
        if safe_get(reasoning_data, 'overall'):
            formatted_parts.append(safe_get(reasoning_data, 'overall'))
        
        # Add structured criteria
        for criterion, header in criteria_mapping.items():
            criterion_value = safe_get(reasoning_data, criterion)
            if criterion_value:
                formatted_parts.append(f"{header}: {criterion_value}")
        
        return ' '.join(formatted_parts)
    
    def _parse_judge_response(self, response_text: str) -> LLMJudgeResponse:
        """
        Parse judge response into structured format using robust parsing.
        
        Args:
            response_text: Raw response from judge model
            
        Returns:
            Parsed LLMJudgeResponse
        """
        try:
            # Use robust parsing from prompt_utils
            from src.utils.prompt_utils import process_llm_response
            from src.utils.safe_get import safe_get
            
            # Create a response object structure that process_llm_response expects
            # Since we already have the extracted text, we'll create a mock response
            mock_response = {"content": [{"text": response_text}]}
            
            # Use the robust process_llm_response method
            json_str = process_llm_response(mock_response)
            
            # Parse the JSON string into a dictionary
            data = json.loads(json_str)
            
            # Use safe_get for all dictionary access to prevent errors
            reasoning_data = safe_get(data, 'reasoning', {})
            
            # Convert structured reasoning to formatted text for dashboard display
            if isinstance(reasoning_data, dict):
                formatted_reasoning = self._format_structured_reasoning(reasoning_data)
            else:
                # Fallback for old format
                formatted_reasoning = str(reasoning_data) if reasoning_data else 'No reasoning provided'
            
            # Validate and create response using safe_get
            return LLMJudgeResponse(
                overall_score=float(safe_get(data, 'overall_score', 50)),
                criteria_scores={
                    k: float(v) for k, v in safe_get(data, 'criteria_scores', {}).items()
                },
                reasoning=formatted_reasoning,
                suggestions=safe_get(data, 'suggestions', [])
            )
            
        except Exception as e:
            self.logger.error(f"Failed to parse judge response: {str(e)}")
            self.logger.debug(f"Raw response: {response_text[:500]}...")
            
            # Fallback to robust parsing with process_llm_response
            try:
                from src.utils.safe_get import safe_get
                
                # Try to use process_llm_response as fallback
                mock_response = {"content": [{"text": response_text}]}
                json_str = process_llm_response(mock_response)
                data = json.loads(json_str)
                
                # Handle structured reasoning in fallback too using safe_get
                reasoning_data = safe_get(data, 'reasoning', {})
                if isinstance(reasoning_data, dict):
                    formatted_reasoning = self._format_structured_reasoning(reasoning_data)
                else:
                    formatted_reasoning = str(reasoning_data) if reasoning_data else 'No reasoning provided'
                
                return LLMJudgeResponse(
                    overall_score=float(safe_get(data, 'overall_score', 50)),
                    criteria_scores={
                        k: float(v) for k, v in safe_get(data, 'criteria_scores', {}).items()
                    },
                    reasoning=formatted_reasoning,
                    suggestions=safe_get(data, 'suggestions', [])
                )
                    
            except Exception as fallback_e:
                self.logger.error(f"Fallback parsing also failed: {str(fallback_e)}")
                
                # Return default response on parse failure
                return LLMJudgeResponse(
                    overall_score=50.0,
                    criteria_scores={},
                    reasoning=f"Failed to parse response: {str(e)}. Fallback also failed: {str(fallback_e)}",
                    suggestions=[]
                )
    
    async def batch_evaluate(
        self,
        evaluations: List[Dict[str, str]],
        show_progress: bool = True
    ) -> List[LLMJudgeResponse]:
        """
        Evaluate multiple extractions in batch.
        
        Args:
            evaluations: List of dicts with 'extracted' and 'ground_truth' keys
            show_progress: Whether to show progress bar
            
        Returns:
            List of LLMJudgeResponse objects
        """
        results = []
        
        if show_progress:
            from tqdm import tqdm
            evaluations = tqdm(evaluations, desc="Judge evaluations")
        
        for eval_data in evaluations:
            from src.utils.safe_get import safe_get
            result = await self.evaluate(
                extracted_text=safe_get(eval_data, 'extracted', ''),
                ground_truth=safe_get(eval_data, 'ground_truth', ''),
                image_context=safe_get(eval_data, 'context')
            )
            results.append(result)
        
        return results
    
    def get_judge_prompt_for_display(
        self,
        extracted: str,
        ground_truth: str
    ) -> str:
        """
        Get formatted judge prompt for display/debugging.
        
        Args:
            extracted: Extracted text
            ground_truth: Ground truth text
            
        Returns:
            Formatted prompt string
        """
        criteria = {
            "accuracy": "Content accuracy compared to ground truth",
            "completeness": "Completeness of extraction",
            "format": "Format and structure preservation"
        }
        
        return self._build_evaluation_prompt(
            extracted,
            ground_truth,
            criteria,
            "Display/debug mode"
        )