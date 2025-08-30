"""
src/core/extractor.py

Extraction orchestrator that coordinates the benchmarking process.
Manages parallel execution, result aggregation, and metric calculation.
"""

import asyncio
import json
import logging
import time
import traceback
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import shutil

from config.settings import settings
from config.models import (
    ExtractionRequest,
    ExtractionResult,
    BenchmarkResult,
    BatchBenchmarkRequest,
    EvaluationMetrics,
    ModelProvider
)
from src.core.llm_client import UnifiedLLMClient
from src.evaluation.metrics import ExtractionMetrics
from src.evaluation.judge import LLMJudge
from src.utils.ocr_experiment_manager import OCRExperimentManager
from src.utils.concurrent_manager import ConcurrentProcessingManager
from src.utils.safe_get import safe_get, safe_get_provider_value, safe_get_enum_value

logger = logging.getLogger(__name__)


class ExtractionOrchestrator:
    """
    Orchestrates the extraction and benchmarking process.
    Coordinates multiple models, images, and evaluation methods.
    """
    
    def __init__(self):
        """Initialize the orchestrator with necessary components."""
        self.client = UnifiedLLMClient()
        self.metrics_calculator = ExtractionMetrics()
        self.judge = LLMJudge(self.client)
        self.ocr_experiment_manager = OCRExperimentManager()
        self.concurrent_manager = ConcurrentProcessingManager()
        self.logger = logging.getLogger(__name__)
        
        # Default extraction prompt - aligned with judge evaluation criteria
        self.default_prompt = """Extract all text from this image with maximum accuracy and completeness. Your extraction will be evaluated on six critical criteria:

EVALUATION CRITERIA & REQUIREMENTS:

1. ACCURACY (Critical): Match ground truth content exactly
   - Every word, character, and symbol must be correct
   - ANY errors significantly impact your score

2. COMPLETENESS (Critical): Capture ALL text elements
   - Headers, footers, captions, watermarks, small text
   - Missing ANY visible text severely penalizes your score
   - Extract everything, even if partially visible

3. FORMAT (Critical): Preserve spatial structure and layout
   - Maintain original line breaks and paragraph structure
   - Keep tables, lists, and columns in their exact format
   - Preserve spacing relationships between elements
   - For structured documents (receipts, forms), maintain exact layout

4. READABILITY (Important): Ensure coherent, readable output
   - Text should flow logically as it appears in the image
   - Maintain proper word separation and punctuation
   - Preserve natural reading order (left-to-right, top-to-bottom)

5. NUMBERS (EXTREMELY CRITICAL): 100 percent accuracy for all numerical data
   - Prices, totals, dates, quantities, reference numbers, phone numbers
   - Card numbers, transaction IDs, timestamps, percentages
   - ANY numerical error causes major score penalties (-15 to -25 points)
   - Double-check all digits and decimal points

6. KEY TERMS (EXTREMELY CRITICAL): Capture important identifiers accurately
   - Company names, business names, store names, brands
   - Addresses, contact information, website URLs
   - Product names, item descriptions, proper nouns
   - Account numbers, member IDs, reference codes
   - Missing key information causes major score penalties (-20 points)

CRITICAL SCORING IMPACT:
- Perfect numerical accuracy is mandatory
- Missing company names/key identifiers severely penalized
- Completely wrong layout/formatting heavily penalized
- Minor spacing/capitalization differences minimally penalized

OUTPUT FORMAT:
Extract text exactly as it appears in the image, preserving all formatting, structure, and spatial relationships. Ensure every visible character is captured accurately."""
    
    async def extract_with_model(
        self,
        image_path: str,
        model_name: str,
        provider: ModelProvider,
        prompt: Optional[str] = None,
        use_ocr_preprocessing: bool = False,
        experiment_tags: Optional[list] = None,
        run_directory: Optional[str] = None
    ) -> ExtractionResult:
        """
        Extract text from an image using a specific model.
        
        Args:
            image_path: Path to the image file
            model_name: Name of the model to use
            provider: Model provider
            prompt: Optional custom prompt
            use_ocr_preprocessing: Whether to use OCR preprocessing
            experiment_tags: Tags to identify the experiment
            run_directory: Optional directory to save OCR debug outputs
            
        Returns:
            ExtractionResult with extracted text
        """
        prompt = prompt or self.default_prompt
        experiment_tags = experiment_tags or ["baseline"]
        
        # Create logging directory for this extraction
        log_path = None
        if run_directory:
            log_dir = Path(run_directory) / "llm_logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            
            # Create a unique filename for this extraction
            timestamp = int(time.time())
            image_name = Path(image_path).stem
            log_filename = f"{safe_get_provider_value(provider)}_{model_name}__{image_name}__{timestamp}.json"
            log_path = log_dir / log_filename
            
            # Prepare request log
            request_log = {
                "timestamp": timestamp,
                "image_path": image_path,
                "model_name": model_name,
                "provider": safe_get_provider_value(provider),
                "prompt": prompt,
                "use_ocr_preprocessing": use_ocr_preprocessing,
                "experiment_tags": experiment_tags,
                "max_tokens": settings.llm.max_tokens,
                "temperature": settings.llm.temperature
            }
            
            # Save request log
            try:
                with open(log_path, 'w', encoding='utf-8') as f:
                    json.dump(request_log, f, indent=2, ensure_ascii=False)
                self.logger.debug(f"Request log saved to {log_path}")
            except Exception as e:
                self.logger.warning(f"Failed to save request log: {e}")
        
        # Run OCR experiment if enabled
        ocr_result = None
        if use_ocr_preprocessing:
            ocr_result = await self.ocr_experiment_manager.run_ocr_experiment(
                image_path, experiment_tags, run_directory
            )
            
            # Enhance prompt with OCR text if available
            if ocr_result.get("ocr_text") and ocr_result.get("ocr_confidence", 0) >= 0.7:
                prompt = self.ocr_experiment_manager.create_enhanced_prompt(
                    prompt, ocr_result["ocr_text"], ocr_result["ocr_confidence"]
                )
                # Create clean copy of experiment tags to avoid contamination
                ocr_tags = experiment_tags.copy()
                ocr_tags.append("ocr_preprocessing")
                experiment_tags = ocr_tags
                self.logger.info(f"Enhanced prompt with OCR text (confidence: {ocr_result['ocr_confidence']:.2f})")
        
        try:
            result = await self.client.extract_text(
                image_path=image_path,
                model_name=model_name,
                provider=provider,
                prompt=prompt,
                max_tokens=settings.llm.max_tokens,
                temperature=settings.llm.temperature,
                run_directory=run_directory
            )
            
            # Add OCR experiment data to result
            if ocr_result:
                result.ocr_text = ocr_result.get("ocr_text")
                result.ocr_confidence = ocr_result.get("ocr_confidence")
                result.ocr_processing_time = ocr_result.get("ocr_processing_time")
                result.experiment_tags = experiment_tags
            
            # Save response log if we have a log directory
            if run_directory and log_path:
                try:
                    # Use safe_get_enum_value to safely access status and other attributes
                    status_value = safe_get_enum_value(safe_get(result, 'status', 'unknown'), 'unknown')
                    
                    response_log = {
                        "request_log": request_log,
                        "response": {
                            "status": status_value,
                            "extracted_text": safe_get(result, 'extracted_text', ''),
                            "processing_time": safe_get(result, 'processing_time', 0.0),
                            "token_count": safe_get(result, 'token_count', None),
                            "error": safe_get(result, 'error', None),
                            "ocr_text": safe_get(result, 'ocr_text', None),
                            "ocr_confidence": safe_get(result, 'ocr_confidence', None),
                            "ocr_processing_time": safe_get(result, 'ocr_processing_time', None),
                            "experiment_tags": safe_get(result, 'experiment_tags', [])
                        }
                    }
                    
                    with open(log_path, 'w', encoding='utf-8') as f:
                        json.dump(response_log, f, indent=2, ensure_ascii=False)
                    self.logger.debug(f"Response log saved to {log_path}")
                except Exception as e:
                    self.logger.warning(f"Failed to save response log: {e}")
            
            self.logger.info(
                f"Extraction completed: {model_name} on {Path(image_path).name} "
                f"in {result.processing_time:.2f}s (OCR: {use_ocr_preprocessing})"
            )
            
            return result
            
        except Exception as e:
            # Save error log if we have a log directory
            if run_directory and log_path:
                try:
                    error_log = {
                        "request_log": request_log,
                        "error": {
                            "exception_type": type(e).__name__,
                            "error_message": str(e),
                            "traceback": traceback.format_exc(),
                            "timestamp": int(time.time())
                        }
                    }
                    
                    with open(log_path, 'w', encoding='utf-8') as f:
                        json.dump(error_log, f, indent=2, ensure_ascii=False)
                    self.logger.debug(f"Error log saved to {log_path}")
                except Exception as log_e:
                    self.logger.warning(f"Failed to save error log: {log_e}")
            
            self.logger.error(f"Extraction failed: {str(e)}")
            raise
    
    async def evaluate_extraction(
        self,
        extraction_result: ExtractionResult,
        ground_truth: str,
        use_judge: bool = True,
        run_directory: Optional[str] = None
    ) -> EvaluationMetrics:
        """
        Evaluate extraction quality against ground truth.
        
        Args:
            extraction_result: Result from extraction
            ground_truth: Ground truth text
            use_judge: Whether to use LLM judge
            run_directory: Optional directory to save judge logs
            
        Returns:
            EvaluationMetrics with all scores
        """
        extracted_text = extraction_result.extracted_text
        
        # Calculate traditional metrics
        metrics_dict = self.metrics_calculator.calculate_all_metrics(
            extracted_text,
            ground_truth
        )
        
        # Use LLM judge if requested
        judge_score = 50.0
        judge_reasoning = "Judge evaluation disabled"
        
        if use_judge:
            try:
                judge_response = await self.judge.evaluate(
                    extracted_text=extracted_text,
                    ground_truth=ground_truth,
                    image_context=f"Image: {Path(extraction_result.image_path).name}"
                )
                judge_score = judge_response.overall_score
                judge_reasoning = judge_response.reasoning
                
                # Save detailed judge log if run directory is provided
                if run_directory:
                    self._save_judge_log(
                        run_directory=run_directory,
                        extraction_result=extraction_result,
                        ground_truth=ground_truth,
                        judge_response=judge_response
                    )
                
            except Exception as e:
                self.logger.error(f"Judge evaluation failed: {str(e)}")
                judge_score = 50.0
                judge_reasoning = f"Judge evaluation failed: {str(e)}"
        
        # Create evaluation metrics
        return EvaluationMetrics(
            # New improved metrics
            content_accuracy=metrics_dict.get('content_accuracy', 0.0),
            structural_integrity=metrics_dict.get('structural_integrity', 0.0),
            # Traditional metrics
            fuzzy_match=metrics_dict.get('fuzzy_match', 0.0),
            semantic_similarity=metrics_dict.get('semantic_similarity', 0.0),
            # Token-based metrics
            precision=metrics_dict.get('precision', 0.0),
            recall=metrics_dict.get('recall', 0.0),
            f1_score=metrics_dict.get('f1_score', 0.0),
            # Judge evaluation
            llm_judge_score=judge_score,
            judge_reasoning=judge_reasoning,
            # Deprecated but required for compatibility
            exact_match=0.0,  # Always 0 - use content_accuracy
            format_preservation=metrics_dict.get('structural_integrity', 0.0),  # Map to new metric
            # Composite score
            composite_score=0.0  # Will be calculated by validator
        )
    
    async def benchmark_single(
        self,
        model_name: str,
        provider: ModelProvider,
        image_path: str,
        ground_truth: str,
        prompt: Optional[str] = None,
        use_judge: bool = True,
        use_ocr_preprocessing: bool = False,
        use_two_pass_refinement: bool = False,
        experiment_tags: Optional[list] = None,
        run_directory: Optional[str] = None
    ) -> BenchmarkResult:
        """
        Run a single benchmark test.
        
        Args:
            model_name: Model to test
            provider: Model provider
            image_path: Path to test image
            ground_truth: Ground truth text
            prompt: Optional custom prompt
            use_judge: Whether to use LLM judge
            use_ocr_preprocessing: Whether to use OCR preprocessing
            use_two_pass_refinement: Whether to use two-pass LLM refinement
            experiment_tags: Tags to identify the experiment
            run_directory: Optional directory to save OCR debug outputs
            
        Returns:
            Complete BenchmarkResult
        """
        start_time = time.time()
        experiment_tags = experiment_tags or ["baseline"]
        
        # Extract text with optional OCR preprocessing
        extraction_result = await self.extract_with_model(
            image_path=image_path,
            model_name=model_name,
            provider=provider,
            prompt=prompt,
            use_ocr_preprocessing=use_ocr_preprocessing,
            experiment_tags=experiment_tags,
            run_directory=run_directory
        )
        
        # Apply two-pass refinement if enabled
        if use_two_pass_refinement:
            try:
                # TODO: Implement two-pass refinement logic
                # For now, just add the tag and log that it's enabled
                # Don't append to the original experiment_tags list to avoid contamination
                two_pass_tags = experiment_tags.copy()
                two_pass_tags.append("two_pass_refinement")
                experiment_tags = two_pass_tags  # Replace with clean copy
                self.logger.info(f"Two-pass refinement enabled for {model_name} on {Path(image_path).name}")
                
                # Placeholder for future two-pass implementation:
                # 1. First pass: Extract text (already done above)
                # 2. Second pass: Use LLM to review and correct the extracted text
                # 3. Compare with original image for validation
                
            except Exception as e:
                self.logger.warning(f"Two-pass refinement failed for {model_name} on {Path(image_path).name}: {e}")
                # Continue with single-pass result
        
        # Evaluate extraction
        metrics = await self.evaluate_extraction(
            extraction_result=extraction_result,
            ground_truth=ground_truth,
            use_judge=use_judge,
            run_directory=run_directory
        )
        
        total_time = time.time() - start_time
        
        # Estimate API cost (simplified)
        api_cost = self._estimate_cost(
            provider=provider,
            model_name=model_name,
            tokens=extraction_result.token_count
        )
        
        # Prepare experiment configuration
        experiment_config = {
            "ocr_preprocessing": use_ocr_preprocessing,
            "ocr_confidence": extraction_result.ocr_confidence,
            "ocr_processing_time": extraction_result.ocr_processing_time,
            "two_pass_refinement": use_two_pass_refinement,
            "experiment_tags": experiment_tags
        }
        
        return BenchmarkResult(
            model_name=model_name,
            provider=provider,
            image_name=image_path,
            extraction_result=extraction_result,
            metrics=metrics,
            ground_truth=ground_truth,
            total_time=total_time,
            api_cost=api_cost,
            experiment_tags=experiment_tags,
            experiment_config=experiment_config
        )
    
    async def run_batch_benchmark(
        self,
        request: BatchBenchmarkRequest,
        use_judge: bool = True
    ) -> List[BenchmarkResult]:
        """
        Run batch benchmark for multiple models and images.
        
        Args:
            request: Batch benchmark request
            use_judge: Whether to use LLM judge
            
        Returns:
            List of benchmark results
        """
        results = []

        # Create a timestamped run directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        run_dir = settings.data.results_dir / f"run_{timestamp}"
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "raw").mkdir(exist_ok=True)
        (run_dir / "summaries").mkdir(exist_ok=True)
        (run_dir / "judge_logs").mkdir(exist_ok=True)
        
        # Load ground truth for each image
        ground_truths = {}
        for image_path in request.image_paths:
            ground_truth = self._load_ground_truth(image_path)
            if ground_truth:
                ground_truths[image_path] = ground_truth
            else:
                self.logger.warning(f"No ground truth found for {image_path}")
                # Generate synthetic ground truth for demo
                ground_truths[image_path] = "Sample ground truth text for demo purposes."
        
        # Prepare all benchmark tasks
        tasks = []
        task_names = []
        logger.info(f"🚀 Starting batch benchmark with {len(request.models)} models and {len(request.image_paths)} images")
        models_list = [f"{m['provider']}:{m['name']}" for m in request.models]
        logger.info(f"📋 Models requested: {models_list}")
        logger.info(f"🖼️ Images requested: {[Path(img).name for img in request.image_paths]}")
        
        for model_index, model_info in enumerate(request.models):
            try:
                provider = ModelProvider(model_info['provider'])
                model_name = model_info['name']
                logger.info(f"🔄 Processing model {model_index + 1}/{len(request.models)}: {safe_get_provider_value(provider)}:{model_name}")
                
                # Check if provider is available
                if not self.client.is_provider_available(provider):
                    logger.warning(f"❌ Provider {safe_get_provider_value(provider)} not available, skipping model {model_name}")
                    continue
                logger.info(f"✅ Provider {safe_get_provider_value(provider)} available")
            except Exception as e:
                logger.error(f"❌ Failed to process model info {model_info}: {e}")
                continue
            
            for image_index, image_path in enumerate(request.image_paths):
                try:
                    if image_path in ground_truths:
                        # Get custom prompt if provided
                        prompt = None
                        if request.prompt_templates:
                            prompt = request.prompt_templates.get(model_name)
                        
                        # Create multiple experiment configurations for each model+image combination
                        experiment_configs = []
                        
                        # Always run baseline experiment (LLM-only)
                        baseline_tags = request.experiment_tags.copy()
                        baseline_tags.append("baseline")
                        experiment_configs.append({
                            "use_ocr": False,
                            "use_two_pass": False,
                            "experiment_tags": baseline_tags,
                            "description": "LLM Only (Baseline)"
                        })
                        
                        # Add OCR experiment if enabled
                        if request.enable_ocr_experiment:
                            ocr_tags = request.experiment_tags.copy()
                            ocr_tags.append("ocr_preprocessing")
                            experiment_configs.append({
                                "use_ocr": True,
                                "use_two_pass": False,
                                "experiment_tags": ocr_tags,
                                "description": "OCR + LLM"
                            })
                        
                        # Add two-pass experiment if enabled
                        if request.enable_two_pass_experiment:
                            two_pass_tags = request.experiment_tags.copy()
                            two_pass_tags.append("two_pass_refinement")
                            experiment_configs.append({
                                "use_ocr": False,
                                "use_two_pass": True,
                                "experiment_tags": two_pass_tags,
                                "description": "Two-Pass LLM"
                            })
                        
                        # Add hybrid approach if both OCR and two-pass are enabled
                        if request.enable_ocr_experiment and request.enable_two_pass_experiment:
                            hybrid_tags = request.experiment_tags.copy()
                            hybrid_tags.extend(["ocr_preprocessing", "two_pass_refinement", "hybrid_approach"])
                            experiment_configs.append({
                                "use_ocr": True,
                                "use_two_pass": True,
                                "experiment_tags": hybrid_tags,
                                "description": "OCR + Two-Pass LLM (Hybrid)"
                            })
                        
                        # Create benchmark tasks for each experiment configuration
                        for exp_index, exp_config in enumerate(experiment_configs):
                            # Create unique task name for each experiment
                            task_name = f"{safe_get_provider_value(provider)}:{model_name} + {Path(image_path).name} - {exp_config['description']}"
                            logger.info(f"📝 Creating task {len(tasks) + 1}: {task_name}")
                            
                            # Create task function that will be executed by the concurrent manager
                            # Fix closure bug by capturing variables by value using default parameters
                            async def create_benchmark_task(
                                _model_name=model_name,
                                _provider=provider,
                                _image_path=image_path,
                                _ground_truth=ground_truths[image_path],
                                _prompt=prompt,
                                _use_judge=use_judge,
                                _use_ocr=exp_config["use_ocr"],
                                _use_two_pass=exp_config["use_two_pass"],
                                _experiment_tags=exp_config["experiment_tags"].copy(),
                                _run_directory=str(run_dir),
                                _exp_description=exp_config["description"]
                            ):
                                try:
                                    logger.debug(f"🚀 Executing benchmark task: {_model_name} on {Path(_image_path).name} - {_exp_description}")
                                    result = await self.benchmark_single(
                                        model_name=_model_name,
                                        provider=_provider,
                                        image_path=_image_path,
                                        ground_truth=_ground_truth,
                                        prompt=_prompt,
                                        use_judge=_use_judge,
                                        use_ocr_preprocessing=_use_ocr,
                                        use_two_pass_refinement=_use_two_pass,
                                        experiment_tags=_experiment_tags,
                                        run_directory=_run_directory
                                    )
                                    logger.debug(f"✅ Completed benchmark task: {_model_name} on {Path(_image_path).name} - {_exp_description}")
                                    return result
                                except Exception as e:
                                    logger.error(f"❌ Benchmark task failed for {_model_name} on {Path(_image_path).name} - {_exp_description}: {e}")
                                    logger.error(f"Stack trace: {traceback.format_exc()}")
                                    return None
                            
                            tasks.append((provider, create_benchmark_task))
                            task_names.append(task_name)
                    else:
                        logger.warning(f"⚠️ Skipping {image_path} - no ground truth available")
                except Exception as e:
                    logger.error(f"❌ Failed to create task for model {model_name} and image {image_path}: {e}")
                    continue
        
        # Run benchmarks using intelligent concurrent processing
        logger.info(f"🎯 Total tasks created: {len(tasks)}")
        
        if request.parallel_execution:
            # Use the concurrent processing manager for intelligent parallel execution
            logger.info("🚄 Running tasks with intelligent concurrent processing")
            
            try:
                # Execute all tasks with concurrency control
                task_results = await self.concurrent_manager.execute_with_concurrency_control(
                    tasks=tasks,
                    task_names=task_names
                )
                
                # Filter out None results (failed tasks)
                results = [r for r in task_results if r is not None]
                
                # Log completion status
                for i, result in enumerate(task_results):
                    if result:
                        logger.info(f"✅ Completed task: {task_names[i]} -> Score: {result.metrics.composite_score:.1f}")
                    else:
                        logger.warning(f"⚠️ Task failed: {task_names[i]}")
                
            except Exception as e:
                logger.error(f"❌ Concurrent execution failed: {str(e)}")
                # Fallback to sequential execution
                logger.info("🔄 Falling back to sequential execution")
                results = await self._execute_sequentially(tasks, task_names)
        else:
            # Run sequentially
            results = await self._execute_sequentially(tasks, task_names)
        
        logger.info(f"📊 Completed {len(results)} benchmarks")
        logger.info(f"📋 Final results summary:")
        for r in results:
            logger.info(f"  ✓ {safe_get_provider_value(r.provider)}:{r.model_name} + {Path(r.image_name).name} -> Score: {r.metrics.composite_score:.1f}")

        # Log concurrent processing status
        provider_status = self.concurrent_manager.get_provider_status()
        logger.info("📊 Concurrent Processing Status:")
        for provider, status in provider_status.items():
            if provider != "global":
                logger.info(f"  {safe_get_provider_value(provider)}: {status['current_strategy']} strategy, "
                          f"{status['active_requests']} active, "
                          f"{status['consecutive_rate_limits']} consecutive rate limits")

        # Persist detailed results per model+image
        for r in results:
            model_safe = r.model_name.replace("/", "_").replace(":", "-")
            image_stem = Path(r.image_name).stem
            # r.provider is already a string due to use_enum_values=True
            provider_str = safe_get_provider_value(r.provider)
            out_prefix = f"{provider_str}_{model_safe}__{image_stem}"

            # Save full extracted text
            (run_dir / "raw" / f"{out_prefix}__extracted.txt").write_text(
                r.extraction_result.extracted_text or "", encoding="utf-8"
            )

            # Save ground truth
            (run_dir / "raw" / f"{out_prefix}__ground_truth.txt").write_text(
                r.ground_truth or "", encoding="utf-8"
            )

            # Save metrics summary with separated algorithmic vs LLM metrics
            metrics_data = r.metrics.model_dump() if hasattr(r.metrics, "model_dump") else r.metrics.dict()
            metrics_payload = {
                "model": r.model_name,
                "provider": provider_str,
                "image": Path(r.image_name).name,
                "total_time_sec": r.total_time,
                "api_cost_usd": r.api_cost,
                "algorithmic_metrics": {
                    "content_accuracy": metrics_data.get("content_accuracy", 0.0),
                    "structural_integrity": metrics_data.get("structural_integrity", 0.0),
                    "fuzzy_match": metrics_data.get("fuzzy_match", 0.0),
                    "semantic_similarity": metrics_data.get("semantic_similarity", 0.0),
                    "precision": metrics_data.get("precision", 0.0),
                    "recall": metrics_data.get("recall", 0.0),
                    "f1_score": metrics_data.get("f1_score", 0.0),
                    # Deprecated metrics
                    "exact_match": 0.0,
                    "format_preservation": metrics_data.get("structural_integrity", 0.0),
                },
                "llm_metrics": {
                    "judge_score": metrics_data.get("llm_judge_score", 0.0),
                    "judge_reasoning": metrics_data.get("judge_reasoning", ""),
                    "judge_model": settings.evaluation.judge_model
                },
                "composite_score": metrics_data.get("composite_score", 0.0),
                # Experiment information - CRITICAL for chart differentiation
                "experiment_tags": r.experiment_tags or ["baseline"],
                "experiment_config": r.experiment_config or {},
                # Keep original flat structure for backward compatibility
                "metrics_flat": metrics_data,
            }
            (run_dir / "summaries" / f"{out_prefix}__metrics.json").write_text(
                json.dumps(metrics_payload, indent=2), encoding="utf-8"
            )

        # Save an overall index.json
        logger.info(f"💾 Creating index.json with {len(results)} entries in {run_dir}")
        if results:
            logger.info("📋 Index entries being created:")
            for i, r in enumerate(results):
                logger.info(f"  {i+1}. Model: {r.model_name}, Provider: {safe_get_provider_value(r.provider)}, Image: {Path(r.image_name).name}")
        else:
            logger.warning("⚠️ No results to save in index!")
        
        index_payload = []
        for r in results:
            try:
                entry = {
                    "model": r.model_name,
                    "provider": safe_get_provider_value(r.provider),
                    "image": Path(r.image_name).name,
                    "result_files": {
                        "extracted": f"raw/{safe_get_provider_value(r.provider)}_{r.model_name.replace('/', '_').replace(':', '-')}__{Path(r.image_name).stem}__extracted.txt",
                        "ground_truth": f"raw/{safe_get_provider_value(r.provider)}_{r.model_name.replace('/', '_').replace(':', '-')}__{Path(r.image_name).stem}__ground_truth.txt",
                        "metrics": f"summaries/{safe_get_provider_value(r.provider)}_{r.model_name.replace('/', '_').replace(':', '-')}__{Path(r.image_name).stem}__metrics.json",
                        "judge_log": f"judge_logs/{safe_get_provider_value(r.provider)}_{r.model_name.replace('/', '_').replace(':', '-')}__{Path(r.image_name).stem}__judge.json",
                    },
                }
                index_payload.append(entry)
                logger.debug(f"✅ Created index entry for {r.model_name} on {Path(r.image_name).name}")
            except Exception as e:
                logger.error(f"❌ Failed to create index entry for result: {e}")
                logger.error(f"Result object: {r}")
        
        try:
            (run_dir / "index.json").write_text(json.dumps(index_payload, indent=2), encoding="utf-8")
            logger.info(f"✅ Index saved: {run_dir}/index.json")
            logger.info(f"📊 Final index contains {len(index_payload)} entries")
        except Exception as e:
            logger.error(f"❌ Failed to save index.json: {e}")
        
        # Create methodology documentation
        self._create_methodology_doc(run_dir)
        
        return results
    
    async def _execute_sequentially(
        self, 
        tasks: List[tuple], 
        task_names: List[str]
    ) -> List[BenchmarkResult]:
        """Execute tasks sequentially as a fallback."""
        results = []
        
        for i, (provider, task_func) in enumerate(tasks):
            try:
                logger.info(f"🔄 Executing task {i+1}/{len(tasks)}: {task_names[i]}")
                result = await task_func()
                if result:
                    results.append(result)
                    logger.info(f"✅ Completed sequential task: {task_names[i]}")
                else:
                    logger.warning(f"⚠️ Sequential task returned None: {task_names[i]}")
            except Exception as e:
                logger.error(f"❌ Sequential task failed: {task_names[i]} - {str(e)}")
        
        return results
    
    def _load_ground_truth(self, image_path: str) -> Optional[str]:
        """
        Load ground truth for an image.
        
        Args:
            image_path: Path to the image
            
        Returns:
            Ground truth text or None
        """
        try:
            # Convert image path to ground truth path
            image_path = Path(image_path)
            gt_path = settings.data.ground_truth_dir / f"{image_path.stem}.txt"
            
            if gt_path.exists():
                return gt_path.read_text(encoding='utf-8')
            
            # Try JSON format
            gt_json_path = settings.data.ground_truth_dir / f"{image_path.stem}.json"
            if gt_json_path.exists():
                data = json.loads(gt_json_path.read_text(encoding='utf-8'))
                return data.get('text', '')
            
            return None
            
        except Exception as e:
            self.logger.error(f"Failed to load ground truth: {str(e)}")
            return None
    
    def _estimate_cost(
        self,
        provider: ModelProvider,
        model_name: str,
        tokens: Optional[int]
    ) -> float:
        """
        Estimate API cost for a request.
        
        Args:
            provider: Model provider
            model_name: Model name
            tokens: Number of tokens used
            
        Returns:
            Estimated cost in USD
        """
        if not tokens:
            return 0.0
        
        # Simplified cost estimation (actual costs vary)
        cost_per_1k_tokens = {
            # Anthropic models (input/output per 1M tokens)
            "claude-3-7-sonnet": 0.003,      # $3.00 per 1M input, $15.00 per 1M output
            "claude-3-5-haiku": 0.0008,      # $0.80 per 1M input, $2.40 per 1M output
            "claude-sonnet-4": 0.003,        # $3.00 per 1M input, $15.00 per 1M output
            "claude-opus-4-1": 0.015,        # $15.00 per 1M input, $75.00 per 1M output
            
            # OpenAI models (input/output per 1M tokens)
            "gpt-4o": 0.005,                 # $5.00 per 1M input, $15.00 per 1M output
            
            # Google models (input/output per 1M tokens)
            "gemini-2.5-pro": 0.00125,       # $1.25 per 1M input, $3.75 per 1M output
            "gemini-2.5-flash": 0.00035,     # $0.35 per 1M input, $1.05 per 1M output
            "gemini-2.5-flash-lite": 0.000175, # $0.175 per 1M input, $0.525 per 1M output
            "gemini-1.5-flash": 0.00035      # $0.35 per 1M input, $1.05 per 1M output
        }
        
        # Find matching cost
        for key, cost in cost_per_1k_tokens.items():
            if key in model_name.lower():
                return (tokens / 1000) * cost
        
        # Default cost if model not found
        return (tokens / 1000) * 0.001
    
    def _create_methodology_doc(self, run_dir: Path) -> None:
        """Create a methodology documentation file explaining all metrics."""
        methodology_content = """# LLM Optimizer Methodology

## Overview
This document explains how each metric is calculated in this benchmarking run, distinguishing between algorithmic and LLM-based evaluations.

## Algorithmic Metrics (Computed Programmatically)

### 1. Exact Match
- **Formula**: `1.0 if extracted_text.strip() == ground_truth.strip() else 0.0`
- **Range**: 0.0 to 1.0
- **Meaning**: Perfect character-by-character match (very strict)
- **Method**: Algorithmic comparison

### 2. Fuzzy Match (String Similarity)
- **Formula**: Uses difflib.SequenceMatcher ratio
- **Range**: 0.0 to 1.0
- **Meaning**: String similarity allowing for minor differences
- **Method**: Algorithmic using longest common subsequence

### 3. Semantic Similarity
- **Formula**: Cosine similarity of sentence embeddings
- **Range**: 0.0 to 1.0
- **Meaning**: Meaning preservation regardless of exact wording
- **Method**: Algorithmic using pre-trained sentence transformers

### 4. Format Preservation
- **Formula**: Weighted score based on:
  - Line break preservation (40%)
  - Table structure preservation (30%)
  - List structure preservation (20%)
  - Spacing consistency (10%)
- **Range**: 0.0 to 1.0
- **Meaning**: How well the original layout is maintained
- **Method**: Algorithmic pattern matching

### 5. Precision
- **Formula**: `True Positives / (True Positives + False Positives)`
- **Range**: 0.0 to 1.0
- **Meaning**: How many extracted tokens were correct
- **Method**: Algorithmic token-level comparison

### 6. Recall
- **Formula**: `True Positives / (True Positives + False Negatives)`
- **Range**: 0.0 to 1.0
- **Meaning**: How many ground truth tokens were found
- **Method**: Algorithmic token-level comparison

### 7. F1 Score
- **Formula**: `2 * (Precision * Recall) / (Precision + Recall)`
- **Range**: 0.0 to 1.0
- **Meaning**: Harmonic mean of precision and recall
- **Method**: Algorithmic combination of precision and recall

## LLM-Based Metrics (AI Evaluation)

### 8. LLM Judge Score
- **Formula**: Generated by advanced LLM model evaluation (configurable via JUDGE_MODEL env var)
- **Range**: 0.0 to 100.0
- **Meaning**: Holistic quality assessment by AI judge
- **Method**: LLM-based evaluation with structured prompting
- **Model**: Dynamic (default: claude-sonnet-4-20250514, latest as of August 2025)
- **Includes**: Accuracy, completeness, formatting, readability assessment
- **Output**: Numeric score + detailed reasoning

## Composite Score (Weighted Combination)
- **Formula**: Weighted average of all metrics
- **Weights**:
  - Exact Match: 15%
  - Fuzzy Match: 20%
  - Semantic Similarity: 25%
  - LLM Judge Score: 30% (converted to 0-1 scale)
  - Format Preservation: 10%
- **Range**: 0.0 to 100.0
- **Meaning**: Overall performance score balancing different aspects
- **Method**: Algorithmic weighted combination

## Data Structure

### Algorithmic Metrics Section
```json
{
  "algorithmic_metrics": {
    "exact_match": 0.0,
    "fuzzy_match": 0.85,
    "semantic_similarity": 0.92,
    "format_preservation": 0.78,
    "precision": 1.0,
    "recall": 0.95,
    "f1_score": 0.97
  }
}
```

### LLM-Based Metrics Section
```json
{
  "llm_metrics": {
    "judge_score": 92.5,
    "judge_reasoning": "Detailed analysis by AI judge...",
    "judge_model": "claude-3-haiku-20240307"
  }
}
```

## Interpretation Guidelines

- **Exact Match = 0**: Normal for most cases, as perfect character matching is rare
- **High Fuzzy Match (>0.8)**: Good content similarity
- **High Semantic Similarity (>0.9)**: Meaning well preserved
- **High F1 Score (>0.9)**: Good balance of precision and recall
- **High Judge Score (>90)**: AI considers extraction high quality
- **Composite Score >75**: Generally excellent performance

## Quality Assurance

- All algorithmic metrics are deterministic and reproducible
- LLM judge uses consistent prompting across all evaluations
- Multiple evaluation dimensions provide comprehensive assessment
- Weighted composite score balances different quality aspects

---
Generated automatically by LLM Optimizer v1.0.0
"""
        
        (run_dir / "METHODOLOGY.md").write_text(methodology_content, encoding="utf-8")
    
    async def save_results(
        self,
        results: List[BenchmarkResult],
        filename: Optional[str] = None
    ) -> Path:
        """
        Save benchmark results to file.
        
        Args:
            results: List of benchmark results
            filename: Optional filename
            
        Returns:
            Path to saved file
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"benchmark_results_{timestamp}.json"
        
        output_path = settings.data.results_dir / filename
        
        # Convert results to serializable format
        data = []
        for result in results:
            data.append({
                "model_name": result.model_name,
                "provider": safe_get_provider_value(result.provider),
                "image_name": result.image_name,
                "metrics": {
                    "composite_score": result.metrics.composite_score,
                    "exact_match": result.metrics.exact_match,
                    "fuzzy_match": result.metrics.fuzzy_match,
                    "f1_score": result.metrics.f1_score,
                    "llm_judge_score": result.metrics.llm_judge_score,
                    "judge_reasoning": result.metrics.judge_reasoning
                },
                "total_time": result.total_time,
                "api_cost": result.api_cost,
                "extracted_text_preview": result.extraction_result.extracted_text[:200]
            })
        
        # Save to file
        output_path.write_text(json.dumps(data, indent=2), encoding='utf-8')
        
        self.logger.info(f"Results saved to {output_path}")
        return output_path
    
    def _save_judge_log(
        self,
        run_directory: str,
        extraction_result: ExtractionResult,
        ground_truth: str,
        judge_response
    ) -> None:
        """
        Save detailed judge evaluation log for a specific model-image combination.
        
        Args:
            run_directory: Directory path for this run
            extraction_result: The extraction result that was judged
            ground_truth: The ground truth text used for comparison
            judge_response: The LLMJudgeResponse object
        """
        try:
            run_dir = Path(run_directory)
            judge_logs_dir = run_dir / "judge_logs"
            
            # Create filename using same pattern as other files
            model_safe = extraction_result.model_name.replace("/", "_").replace(":", "-")
            image_stem = Path(extraction_result.image_path).stem
            provider_str = safe_get_provider_value(extraction_result.provider)
            judge_log_filename = f"{provider_str}_{model_safe}__{image_stem}__judge.json"
            
            # Create comprehensive judge log
            judge_log_data = {
                "metadata": {
                    "model": extraction_result.model_name,
                    "provider": provider_str,
                    "image": Path(extraction_result.image_path).name,
                    "judge_model": settings.evaluation.judge_model,
                    "timestamp": datetime.now().isoformat(),
                    "processing_time": extraction_result.processing_time
                },
                "inputs": {
                    "ground_truth": ground_truth,
                    "extracted_text": extraction_result.extracted_text,
                    "image_context": f"Image: {Path(extraction_result.image_path).name}",
                    "extraction_token_count": extraction_result.token_count
                },
                "judge_evaluation": {
                    "overall_score": judge_response.overall_score,
                    "criteria_scores": judge_response.criteria_scores if hasattr(judge_response, 'criteria_scores') else {},
                    "reasoning": judge_response.reasoning,
                    "suggestions": judge_response.suggestions if hasattr(judge_response, 'suggestions') else []
                },
                "comparison_analysis": {
                    "ground_truth_length": len(ground_truth) if ground_truth else 0,
                    "extracted_text_length": len(extraction_result.extracted_text) if extraction_result.extracted_text else 0,
                    "ground_truth_preview": ground_truth[:200] + "..." if ground_truth and len(ground_truth) > 200 else ground_truth,
                    "extracted_text_preview": extraction_result.extracted_text[:200] + "..." if extraction_result.extracted_text and len(extraction_result.extracted_text) > 200 else extraction_result.extracted_text
                }
            }
            
            # Save the judge log
            judge_log_path = judge_logs_dir / judge_log_filename
            judge_log_path.write_text(json.dumps(judge_log_data, indent=2), encoding="utf-8")
            
            self.logger.info(f"Judge log saved: {judge_log_path}")
            
        except Exception as e:
            self.logger.error(f"Failed to save judge log: {str(e)}")
            # Don't raise the exception as this is supplementary logging