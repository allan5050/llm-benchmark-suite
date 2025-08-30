"""
src/evaluation/metrics.py

Comprehensive metrics for evaluating text extraction quality.
Includes traditional NLP metrics and custom extraction-specific metrics.
"""

import re
import logging
from typing import Dict, List, Tuple, Optional, Any
from collections import Counter
import numpy as np
from sklearn.metrics import precision_recall_fscore_support
from rapidfuzz import fuzz
import textdistance

logger = logging.getLogger(__name__)


class ExtractionMetrics:
    """
    Comprehensive metrics calculator for text extraction evaluation.
    Combines multiple approaches for robust quality assessment.
    """
    
    def __init__(self):
        """Initialize metrics calculator."""
        self.logger = logging.getLogger(__name__)
        
    def calculate_all_metrics(
        self,
        extracted: str,
        ground_truth: str
    ) -> Dict[str, float]:
        """
        Calculate all available metrics.
        
        Args:
            extracted: Extracted text from model
            ground_truth: Ground truth text
            
        Returns:
            Dictionary of metric names to scores
        """
        metrics = {}
        
        # New improved metrics
        metrics['content_accuracy'] = self.content_accuracy_score(extracted, ground_truth)
        metrics['structural_integrity'] = self.structural_integrity_score(extracted, ground_truth)
        
        # Traditional metrics
        metrics['fuzzy_match'] = self.fuzzy_match(extracted, ground_truth)
        metrics['semantic_similarity'] = self.semantic_similarity(extracted, ground_truth)
        
        # Token-based metrics
        token_metrics = self.token_metrics(extracted, ground_truth)
        metrics.update(token_metrics)
        
        # Deprecated metrics (kept for compatibility)
        metrics['exact_match'] = 0.0  # Always 0 - use content_accuracy instead
        metrics['format_preservation'] = metrics['structural_integrity']  # Map to new metric
        
        return metrics
    
    def content_accuracy_score(self, extracted: str, ground_truth: str) -> float:
        """
        Calculate content accuracy using multiple heuristics.
        Better than exact_match as it accounts for meaningful content preservation.
        """
        if not ground_truth.strip():
            return 1.0 if not extracted.strip() else 0.0
        
        # Combine multiple factors
        fuzzy_score = self.fuzzy_match(extracted, ground_truth)
        number_score = self.number_extraction_accuracy(extracted, ground_truth)
        key_terms_score = self.key_term_recall(extracted, ground_truth)
        
        # Weight important factors more heavily
        content_score = (
            fuzzy_score * 0.4 +          # Overall similarity
            number_score * 0.4 +         # Critical for documents with numbers
            key_terms_score * 0.2        # Important terms preserved
        )
        
        return min(1.0, content_score)
    
    def structural_integrity_score(self, extracted: str, ground_truth: str) -> float:
        """
        Calculate structural integrity using layout preservation analysis.
        Better than format_preservation with more comprehensive checks.
        """
        if not ground_truth.strip():
            return 1.0 if not extracted.strip() else 0.0
        
        # Multiple structural factors
        line_preservation = self._calculate_line_preservation(extracted, ground_truth)
        spacing_preservation = self._calculate_spacing_preservation(extracted, ground_truth)
        section_preservation = self._calculate_section_preservation(extracted, ground_truth)
        table_preservation = self._calculate_table_preservation(extracted, ground_truth)
        
        # Weighted combination
        structural_score = (
            line_preservation * 0.25 +
            spacing_preservation * 0.20 +
            section_preservation * 0.30 +
            table_preservation * 0.25
        )
        
        return min(1.0, structural_score)
    
    def _calculate_line_preservation(self, extracted: str, ground_truth: str) -> float:
        """Calculate how well line breaks are preserved."""
        gt_lines = ground_truth.split('\n')
        ext_lines = extracted.split('\n')
        
        # Compare line count similarity
        line_count_ratio = min(len(ext_lines), len(gt_lines)) / max(len(ext_lines), len(gt_lines))
        
        # Compare content distribution across lines
        gt_non_empty = [line.strip() for line in gt_lines if line.strip()]
        ext_non_empty = [line.strip() for line in ext_lines if line.strip()]
        
        if not gt_non_empty:
            return 1.0 if not ext_non_empty else 0.0
        
        content_similarity = len(set(gt_non_empty) & set(ext_non_empty)) / len(set(gt_non_empty) | set(ext_non_empty))
        
        return (line_count_ratio + content_similarity) / 2
    
    def _calculate_spacing_preservation(self, extracted: str, ground_truth: str) -> float:
        """Calculate how well spacing patterns are preserved."""
        # Analyze spacing patterns
        gt_spaces = re.findall(r'\s+', ground_truth)
        ext_spaces = re.findall(r'\s+', extracted)
        
        if not gt_spaces:
            return 1.0 if not ext_spaces else 0.8
        
        # Compare spacing diversity
        gt_space_types = set(gt_spaces)
        ext_space_types = set(ext_spaces)
        
        space_type_similarity = len(gt_space_types & ext_space_types) / len(gt_space_types | ext_space_types)
        
        return space_type_similarity
    
    def _calculate_section_preservation(self, extracted: str, ground_truth: str) -> float:
        """Calculate how well document sections are preserved."""
        # Look for section indicators (headers, separators, etc.)
        gt_sections = self._identify_sections(ground_truth)
        ext_sections = self._identify_sections(extracted)
        
        if not gt_sections:
            return 1.0 if not ext_sections else 0.8
        
        section_overlap = len(set(gt_sections) & set(ext_sections)) / len(set(gt_sections))
        return section_overlap
    
    def _calculate_table_preservation(self, extracted: str, ground_truth: str) -> float:
        """Calculate how well table structures are preserved."""
        # Simple table detection (aligned columns, separators)
        gt_has_table = bool(re.search(r'(\|.*\||\t.*\t|  \w+  )', ground_truth))
        ext_has_table = bool(re.search(r'(\|.*\||\t.*\t|  \w+  )', extracted))
        
        if not gt_has_table:
            return 1.0  # No table to preserve
        
        return 1.0 if ext_has_table else 0.3  # Heavy penalty for missing tables
    
    def _identify_sections(self, text: str) -> List[str]:
        """Identify document sections by headers and separators."""
        lines = text.split('\n')
        sections = []
        
        for line in lines:
            line = line.strip()
            # Look for headers (short lines, all caps, followed by content)
            if line and (line.isupper() or len(line) < 50) and not line.endswith('.'):
                sections.append(line.lower())
        
        return sections
    
    def exact_match(self, extracted: str, ground_truth: str) -> float:
        """
        Calculate exact match score.
        
        Args:
            extracted: Extracted text
            ground_truth: Ground truth text
            
        Returns:
            1.0 if exact match, 0.0 otherwise
        """
        return 1.0 if extracted.strip() == ground_truth.strip() else 0.0
    
    def fuzzy_match(self, extracted: str, ground_truth: str) -> float:
        """
        Calculate fuzzy string matching score using multiple algorithms.
        
        Args:
            extracted: Extracted text
            ground_truth: Ground truth text
            
        Returns:
            Normalized fuzzy match score (0-1)
        """
        if not ground_truth:
            return 0.0 if extracted else 1.0
        
        # Use multiple fuzzy matching algorithms
        scores = [
            fuzz.ratio(extracted, ground_truth) / 100,
            fuzz.token_sort_ratio(extracted, ground_truth) / 100,
            fuzz.token_set_ratio(extracted, ground_truth) / 100,
            fuzz.partial_ratio(extracted, ground_truth) / 100
        ]
        
        # Weight different algorithms
        weights = [0.3, 0.25, 0.25, 0.2]
        weighted_score = sum(s * w for s, w in zip(scores, weights))
        
        return weighted_score
    
    def token_metrics(
        self,
        extracted: str,
        ground_truth: str
    ) -> Dict[str, float]:
        """
        Calculate token-level precision, recall, and F1 score.
        
        Args:
            extracted: Extracted text
            ground_truth: Ground truth text
            
        Returns:
            Dictionary with precision, recall, and f1_score
        """
        # Tokenize texts
        extracted_tokens = self._tokenize(extracted)
        truth_tokens = self._tokenize(ground_truth)
        
        if not truth_tokens:
            return {
                'precision': 0.0 if extracted_tokens else 1.0,
                'recall': 0.0 if extracted_tokens else 1.0,
                'f1_score': 0.0 if extracted_tokens else 1.0
            }
        
        # Calculate token overlap
        extracted_set = set(extracted_tokens)
        truth_set = set(truth_tokens)
        
        # Account for frequency
        extracted_counter = Counter(extracted_tokens)
        truth_counter = Counter(truth_tokens)
        
        # Calculate metrics
        true_positives = sum(
            min(extracted_counter[token], truth_counter[token])
            for token in extracted_set & truth_set
        )
        
        precision = true_positives / len(extracted_tokens) if extracted_tokens else 0.0
        recall = true_positives / len(truth_tokens) if truth_tokens else 0.0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        
        return {
            'precision': precision,
            'recall': recall,
            'f1_score': f1
        }
    
    def character_accuracy(self, extracted: str, ground_truth: str) -> float:
        """
        Calculate character-level accuracy.
        
        Args:
            extracted: Extracted text
            ground_truth: Ground truth text
            
        Returns:
            Character accuracy score (0-1)
        """
        if not ground_truth:
            return 0.0 if extracted else 1.0
        
        # Align strings and calculate accuracy
        max_len = max(len(extracted), len(ground_truth))
        if max_len == 0:
            return 1.0
        
        matches = sum(
            1 for i in range(min(len(extracted), len(ground_truth)))
            if extracted[i] == ground_truth[i]
        )
        
        return matches / max_len
    
    def normalized_edit_distance(self, extracted: str, ground_truth: str) -> float:
        """
        Calculate normalized Levenshtein edit distance.
        
        Args:
            extracted: Extracted text
            ground_truth: Ground truth text
            
        Returns:
            Normalized edit distance (0-1, where 1 is perfect match)
        """
        if not ground_truth and not extracted:
            return 1.0
        
        distance = textdistance.levenshtein(extracted, ground_truth)
        max_len = max(len(extracted), len(ground_truth))
        
        if max_len == 0:
            return 1.0
        
        return 1.0 - (distance / max_len)
    
    def format_preservation_score(self, extracted: str, ground_truth: str) -> float:
        """
        Evaluate how well the extraction preserves formatting and structure.
        
        Args:
            extracted: Extracted text
            ground_truth: Ground truth text
            
        Returns:
            Format preservation score (0-1)
        """
        scores = []
        
        # Check line count similarity
        extracted_lines = extracted.strip().split('\n')
        truth_lines = ground_truth.strip().split('\n')
        line_ratio = min(len(extracted_lines), len(truth_lines)) / max(len(extracted_lines), len(truth_lines), 1)
        scores.append(line_ratio)
        
        # Check paragraph structure
        extracted_paragraphs = re.split(r'\n\s*\n', extracted.strip())
        truth_paragraphs = re.split(r'\n\s*\n', ground_truth.strip())
        para_ratio = min(len(extracted_paragraphs), len(truth_paragraphs)) / max(len(extracted_paragraphs), len(truth_paragraphs), 1)
        scores.append(para_ratio)
        
        # Check indentation patterns
        extracted_indents = [len(line) - len(line.lstrip()) for line in extracted_lines if line.strip()]
        truth_indents = [len(line) - len(line.lstrip()) for line in truth_lines if line.strip()]
        
        if extracted_indents and truth_indents:
            indent_similarity = 1.0 - abs(np.mean(extracted_indents) - np.mean(truth_indents)) / max(np.mean(truth_indents), 1)
            scores.append(max(0, indent_similarity))
        
        return np.mean(scores) if scores else 0.0
    
    def whitespace_accuracy(self, extracted: str, ground_truth: str) -> float:
        """
        Evaluate whitespace preservation accuracy.
        
        Args:
            extracted: Extracted text
            ground_truth: Ground truth text
            
        Returns:
            Whitespace accuracy score (0-1)
        """
        # Compare whitespace patterns
        extracted_ws = re.findall(r'\s+', extracted)
        truth_ws = re.findall(r'\s+', ground_truth)
        
        if not truth_ws:
            return 0.0 if extracted_ws else 1.0
        
        # Check if similar number of whitespace sequences
        ws_ratio = min(len(extracted_ws), len(truth_ws)) / max(len(extracted_ws), len(truth_ws), 1)
        
        # Check if whitespace types match (spaces vs tabs vs newlines)
        extracted_types = Counter(ws for ws in extracted_ws)
        truth_types = Counter(ws for ws in truth_ws)
        
        type_similarity = sum(
            min(extracted_types.get(ws_type, 0), count)
            for ws_type, count in truth_types.items()
        ) / sum(truth_types.values()) if truth_types else 0.0
        
        return (ws_ratio + type_similarity) / 2
    
    def semantic_similarity(self, extracted: str, ground_truth: str) -> float:
        """
        Calculate semantic similarity using simplified approach.
        In production, this would use sentence embeddings.
        
        Args:
            extracted: Extracted text
            ground_truth: Ground truth text
            
        Returns:
            Semantic similarity score (0-1)
        """
        # Simplified semantic similarity using Jaccard similarity of n-grams
        extracted_ngrams = self._get_ngrams(extracted.lower(), n=3)
        truth_ngrams = self._get_ngrams(ground_truth.lower(), n=3)
        
        if not truth_ngrams:
            return 0.0 if extracted_ngrams else 1.0
        
        intersection = extracted_ngrams & truth_ngrams
        union = extracted_ngrams | truth_ngrams
        
        jaccard = len(intersection) / len(union) if union else 0.0
        
        # Also consider word overlap
        extracted_words = set(self._tokenize(extracted.lower()))
        truth_words = set(self._tokenize(ground_truth.lower()))
        
        word_overlap = len(extracted_words & truth_words) / len(truth_words | extracted_words) if (truth_words | extracted_words) else 0.0
        
        # Weighted combination
        return 0.4 * jaccard + 0.6 * word_overlap
    
    def number_extraction_accuracy(self, extracted: str, ground_truth: str) -> float:
        """
        Evaluate accuracy of number extraction (important for receipts, invoices, etc).
        
        Args:
            extracted: Extracted text
            ground_truth: Ground truth text
            
        Returns:
            Number extraction accuracy (0-1)
        """
        # Extract all numbers from both texts
        extracted_numbers = set(re.findall(r'\d+\.?\d*', extracted))
        truth_numbers = set(re.findall(r'\d+\.?\d*', ground_truth))
        
        if not truth_numbers:
            return 0.0 if extracted_numbers else 1.0
        
        # Calculate precision and recall for numbers
        correct = len(extracted_numbers & truth_numbers)
        precision = correct / len(extracted_numbers) if extracted_numbers else 0.0
        recall = correct / len(truth_numbers) if truth_numbers else 0.0
        
        # F1 score for number extraction
        if precision + recall > 0:
            return 2 * (precision * recall) / (precision + recall)
        return 0.0
    
    def key_term_recall(self, extracted: str, ground_truth: str) -> float:
        """
        Calculate recall for key terms (capitalized words, proper nouns, etc).
        
        Args:
            extracted: Extracted text
            ground_truth: Ground truth text
            
        Returns:
            Key term recall score (0-1)
        """
        # Extract key terms (capitalized words, longer words)
        def extract_key_terms(text):
            terms = set()
            # Capitalized words
            terms.update(re.findall(r'\b[A-Z][a-z]+\b', text))
            # All caps words
            terms.update(re.findall(r'\b[A-Z]{2,}\b', text))
            # Long words (likely important)
            terms.update(word for word in self._tokenize(text) if len(word) > 7)
            return terms
        
        extracted_terms = extract_key_terms(extracted)
        truth_terms = extract_key_terms(ground_truth)
        
        if not truth_terms:
            return 0.0 if extracted_terms else 1.0
        
        # Calculate recall of key terms
        found_terms = len(extracted_terms & truth_terms)
        return found_terms / len(truth_terms)
    
    def _tokenize(self, text: str) -> List[str]:
        """
        Tokenize text into words.
        
        Args:
            text: Text to tokenize
            
        Returns:
            List of tokens
        """
        # Simple word tokenization
        tokens = re.findall(r'\b\w+\b', text.lower())
        return tokens
    
    def _get_ngrams(self, text: str, n: int = 3) -> set:
        """
        Get character n-grams from text.
        
        Args:
            text: Input text
            n: N-gram size
            
        Returns:
            Set of n-grams
        """
        text = re.sub(r'\s+', ' ', text)  # Normalize whitespace
        ngrams = set()
        for i in range(len(text) - n + 1):
            ngrams.add(text[i:i + n])
        return ngrams
    
    def calculate_iou_score(self, extracted: str, ground_truth: str) -> float:
        """
        Calculate Intersection over Union (IoU) for character overlap.
        
        Args:
            extracted: Extracted text
            ground_truth: Ground truth text
            
        Returns:
            IoU score (0-1)
        """
        if not extracted and not ground_truth:
            return 1.0
        
        # Character-level IoU
        extracted_chars = set(extracted)
        truth_chars = set(ground_truth)
        
        intersection = len(extracted_chars & truth_chars)
        union = len(extracted_chars | truth_chars)
        
        return intersection / union if union > 0 else 0.0