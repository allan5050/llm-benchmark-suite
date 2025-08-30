"""
Reading Speed Calculator for LLM vs Human Comparison

This module calculates the time difference between human reading and LLM processing
for text extraction tasks, providing business impact metrics.
"""

import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
import json
import re

logger = logging.getLogger(__name__)


class ReadingSpeedCalculator:
    """Calculate reading speed comparisons between humans and LLMs."""
    
    # Human reading speed constants (words per minute)
    HUMAN_READING_SPEEDS = {
        "slow": 150,      # Slow reader
        "average": 250,   # Average adult reader
        "fast": 350,      # Fast reader
        "expert": 500     # Expert/speed reader
    }
    
    # LLM processing speed multipliers (relative to human)
    LLM_SPEED_MULTIPLIERS = {
        "baseline": 15,      # 15x faster than human
        "optimized": 25,     # 25x faster with optimizations
        "parallel": 50,      # 50x faster with parallel processing
        "extreme": 100       # 100x faster for simple tasks
    }
    
    # Document complexity factors affecting reading time
    COMPLEXITY_FACTORS = {
        "simple_text": 1.0,
        "financial_data": 1.3,      # Numbers and formatting
        "legal_documents": 1.5,     # Complex language
        "technical_reports": 1.4,   # Technical terminology
        "forms_and_tables": 1.2,    # Structured data
        "handwritten_text": 1.6,    # OCR challenges
        "mixed_content": 1.25,      # Images, text, tables
    }
    
    # Human workflow factors (beyond just reading)
    HUMAN_WORKFLOW_FACTORS = {
        "reading_only": 1.0,        # Just reading comprehension
        "extraction": 3.0,          # Reading + extracting key info
        "data_entry": 5.0,          # Reading + typing/copying
        "verification": 2.5,        # Reading + double-checking
        "full_workflow": 8.0,       # Complete workflow: read, extract, type, verify
    }
    
    # Parallelization factors for LLMs
    PARALLELIZATION_FACTORS = {
        "sequential": 1.0,          # One at a time
        "moderate": 3.0,            # 3 concurrent API calls
        "high": 5.0,                # 5 concurrent API calls
        "extreme": 10.0,            # 10+ concurrent API calls
    }
    
    def __init__(self):
        """Initialize the reading speed calculator."""
        self.logger = logging.getLogger(__name__)
    
    def calculate_reading_time(
        self, 
        text: str, 
        reading_speed: str = "average",
        complexity: str = "simple_text",
        workflow_type: str = "full_workflow",
        parallelization: str = "high"
    ) -> Dict[str, float]:
        """
        Calculate reading time for a given text.
        
        Args:
            text: Text to analyze
            reading_speed: Human reading speed category
            complexity: Document complexity category
            workflow_type: Type of human workflow (reading_only, extraction, data_entry, verification, full_workflow)
            parallelization: LLM parallelization level
            
        Returns:
            Dictionary with time calculations in seconds
        """
        if not text:
            return {
                "words": 0,
                "characters": 0,
                "human_time_seconds": 0,
                "human_time_minutes": 0,
                "llm_time_seconds": 0,
                "llm_time_minutes": 0,
                "speedup_factor": 0,
                "parallelization_factor": 0,
                "workflow_factor": 0
            }
        
        # Count words and characters
        words = len(text.split())
        characters = len(text)
        
        # Get human reading speed
        wpm = self.HUMAN_READING_SPEEDS.get(reading_speed, 250)
        
        # Calculate base human reading time
        human_time_minutes = words / wpm
        human_time_seconds = human_time_minutes * 60
        
        # Apply complexity factor
        complexity_factor = self.COMPLEXITY_FACTORS.get(complexity, 1.0)
        human_time_seconds *= complexity_factor
        
        # Apply workflow factor (this is the key change - humans do more than just read)
        workflow_factor = self.HUMAN_WORKFLOW_FACTORS.get(workflow_type, 8.0)
        human_time_seconds *= workflow_factor
        
        human_time_minutes = human_time_seconds / 60
        
        # Calculate LLM processing time (baseline speed)
        llm_speedup = self.LLM_SPEED_MULTIPLIERS["baseline"]
        llm_time_seconds = human_time_seconds / llm_speedup
        
        # Apply parallelization factor
        parallelization_factor = self.PARALLELIZATION_FACTORS.get(parallelization, 5.0)
        llm_time_seconds /= parallelization_factor
        
        llm_time_minutes = llm_time_seconds / 60
        
        return {
            "words": words,
            "characters": characters,
            "human_time_seconds": round(human_time_seconds, 2),
            "human_time_minutes": round(human_time_minutes, 2),
            "llm_time_seconds": round(llm_time_seconds, 2),
            "llm_time_minutes": round(llm_time_minutes, 2),
            "speedup_factor": round(llm_speedup * parallelization_factor, 2),
            "parallelization_factor": parallelization_factor,
            "workflow_factor": workflow_factor
        }
    
    def analyze_benchmark_results(
        self, 
        benchmark_data: Dict[str, Any],
        ground_truth_dir: Optional[Path] = None,
        parallelization_level: str = "high"
    ) -> List[Dict[str, Any]]:
        """
        Analyze benchmark results to calculate reading speed comparisons.
        
        Args:
            benchmark_data: Benchmark results data
            ground_truth_dir: Directory containing ground truth files
            
        Returns:
            List of reading speed analysis results
        """
        results = []
        
        if not benchmark_data or "benchmark_results" not in benchmark_data:
            return results
        
        for result in benchmark_data["benchmark_results"]:
            try:
                # Extract image name and find corresponding ground truth
                image_name = result.get("image", "")
                if not image_name:
                    continue
                
                # Get ground truth text
                ground_truth_text = self._get_ground_truth_text(image_name, ground_truth_dir)
                if not ground_truth_text:
                    continue
                
                # Calculate reading times
                reading_analysis = self.calculate_reading_time(
                    ground_truth_text,
                    reading_speed="average",
                    complexity=self._determine_complexity(image_name, ground_truth_text),
                    workflow_type="full_workflow",  # Assume full human workflow
                    parallelization=parallelization_level
                )
                
                # Add benchmark result info
                analysis_result = {
                    "image_name": image_name,
                    "model": result.get("model_name", "Unknown"),
                    "provider": result.get("provider", "Unknown"),
                    "processing_time_seconds": result.get("processing_time", 0),
                    "ground_truth_text": ground_truth_text,
                    "reading_analysis": reading_analysis,
                    "efficiency_metrics": self._calculate_efficiency_metrics(
                        reading_analysis, 
                        result.get("processing_time", 0)
                    )
                }
                
                results.append(analysis_result)
                
            except Exception as e:
                self.logger.error(f"Error analyzing result for {result.get('image', 'Unknown')}: {e}")
                continue
        
        return results
    
    def _get_ground_truth_text(self, image_name: str, ground_truth_dir: Optional[Path] = None) -> Optional[str]:
        """Get ground truth text for an image."""
        try:
            if not ground_truth_dir:
                # Default ground truth directory
                ground_truth_dir = Path("data/ground_truth")
            
            # Extract base name without extension
            base_name = Path(image_name).stem
            
            # Log the search attempt for debugging
            self.logger.info(f"Looking for ground truth for image: {image_name}, base_name: {base_name}")
            
            # Try to find ground truth file with exact match
            gt_file = ground_truth_dir / f"{base_name}.txt"
            if gt_file.exists():
                self.logger.info(f"Found ground truth file: {gt_file}")
                return gt_file.read_text(encoding='utf-8')
            
            # Try JSON format
            gt_json = ground_truth_dir / f"{base_name}.json"
            if gt_json.exists():
                self.logger.info(f"Found ground truth JSON file: {gt_json}")
                data = json.loads(gt_json.read_text(encoding='utf-8'))
                return data.get('text', '')
            
            # If not found, try to find any file that might match
            # This handles cases where the image name and ground truth name might differ slightly
            available_files = list(ground_truth_dir.glob("*.txt"))
            self.logger.info(f"Available ground truth files: {[f.name for f in available_files]}")
            
            # Try to find a close match
            for gt_file in available_files:
                gt_stem = gt_file.stem
                # Check if the stems are similar (handle common variations)
                if (gt_stem.lower() == base_name.lower() or 
                    gt_stem.lower().replace('_', '') == base_name.lower().replace('_', '') or
                    gt_stem.lower().replace('-', '') == base_name.lower().replace('-', '') or
                    base_name.lower() in gt_stem.lower() or
                    gt_stem.lower() in base_name.lower()):
                    self.logger.info(f"Found matching ground truth file: {gt_file}")
                    return gt_file.read_text(encoding='utf-8')
            
            # Additional fallback: try to find files that might have been renamed
            # This handles cases like "PXL_20250807_185445018.jpg" -> "PXL_20250807_185445018.txt"
            for gt_file in available_files:
                gt_stem = gt_file.stem
                # Remove common prefixes/suffixes and compare
                clean_gt = gt_stem.lower().replace('pxl_', '').replace('img-', '').replace('screenshot_', '')
                clean_base = base_name.lower().replace('pxl_', '').replace('img-', '').replace('screenshot_', '')
                
                if clean_gt == clean_base:
                    self.logger.info(f"Found matching ground truth file (cleaned): {gt_file}")
                    return gt_file.read_text(encoding='utf-8')
            
            self.logger.warning(f"No ground truth file found for image: {image_name} (base: {base_name})")
            self.logger.warning(f"Available files: {[f.stem for f in available_files]}")
            return None
            
        except Exception as e:
            self.logger.error(f"Error reading ground truth for {image_name}: {e}")
            return None
    
    def _determine_complexity(self, image_name: str, text: str) -> str:
        """Determine document complexity based on image name and content."""
        image_lower = image_name.lower()
        text_lower = text.lower()
        
        # Check for financial documents
        if any(keyword in image_lower for keyword in ["bank", "account", "invoice", "receipt", "financial"]):
            return "financial_data"
        
        # Check for legal documents
        if any(keyword in image_lower for keyword in ["contract", "legal", "virkatodistus", "certificate"]):
            return "legal_documents"
        
        # Check for forms and tables
        if any(keyword in image_lower for keyword in ["form", "table", "receipt"]) or "\t" in text:
            return "forms_and_tables"
        
        # Check for technical content
        if any(keyword in text_lower for keyword in ["technical", "specification", "manual", "protocol"]):
            return "technical_reports"
        
        # Check for handwritten text indicators
        if any(keyword in text_lower for keyword in ["handwritten", "cursive", "script"]):
            return "handwritten_text"
        
        # Default to simple text
        return "simple_text"
    
    def _calculate_efficiency_metrics(
        self, 
        reading_analysis: Dict[str, float], 
        actual_processing_time: float
    ) -> Dict[str, Any]:
        """Calculate efficiency metrics comparing theoretical vs actual LLM performance."""
        theoretical_llm_time = reading_analysis["llm_time_seconds"]
        actual_llm_time = actual_processing_time
        
        if theoretical_llm_time > 0:
            efficiency_ratio = theoretical_llm_time / actual_llm_time
            speedup_vs_theoretical = actual_llm_time / theoretical_llm_time
        else:
            efficiency_ratio = 0
            speedup_vs_theoretical = 0
        
        return {
            "theoretical_llm_time": theoretical_llm_time,
            "actual_llm_time": actual_llm_time,
            "efficiency_ratio": round(efficiency_ratio, 2),
            "speedup_vs_theoretical": round(speedup_vs_theoretical, 2),
            "human_time_saved_seconds": reading_analysis["human_time_seconds"] - actual_llm_time,
            "human_time_saved_minutes": (reading_analysis["human_time_seconds"] - actual_llm_time) / 60
        }
    
    def generate_summary_statistics(self, analysis_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate summary statistics from reading speed analysis."""
        if not analysis_results:
            return {}
        
        total_images = len(analysis_results)
        total_human_time = sum(r["reading_analysis"]["human_time_seconds"] for r in analysis_results)
        total_llm_time = sum(r["reading_analysis"]["llm_time_seconds"] for r in analysis_results)
        total_actual_llm_time = sum(r["processing_time_seconds"] for r in analysis_results)
        
        # Calculate averages
        avg_human_time = total_human_time / total_images
        avg_llm_time = total_llm_time / total_images
        avg_actual_llm_time = total_actual_llm_time / total_images
        
        # Calculate time savings
        total_time_saved = total_human_time - total_actual_llm_time
        avg_time_saved = total_time_saved / total_images
        
        # Calculate efficiency metrics
        avg_efficiency = sum(r["efficiency_metrics"]["efficiency_ratio"] for r in analysis_results) / total_images
        
        return {
            "total_images": total_images,
            "total_human_time_seconds": round(total_human_time, 2),
            "total_human_time_minutes": round(total_human_time / 60, 2),
            "total_llm_time_seconds": round(total_llm_time, 2),
            "total_actual_llm_time_seconds": round(total_actual_llm_time, 2),
            "avg_human_time_seconds": round(avg_human_time, 2),
            "avg_llm_time_seconds": round(avg_llm_time, 2),
            "avg_actual_llm_time_seconds": round(avg_actual_llm_time, 2),
            "total_time_saved_seconds": round(total_time_saved, 2),
            "total_time_saved_minutes": round(total_time_saved / 60, 2),
            "avg_time_saved_seconds": round(avg_time_saved, 2),
            "avg_efficiency_ratio": round(avg_efficiency, 2),
            "overall_speedup": round(total_human_time / total_actual_llm_time, 2) if total_actual_llm_time > 0 else 0
        }
