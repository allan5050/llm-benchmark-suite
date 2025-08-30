"""
Fuzzy matching utilities for LLM Optimizer.

This module provides various fuzzy string matching algorithms for comparing
extracted text with ground truth.
"""

import logging
from typing import List, Tuple, Dict
from difflib import SequenceMatcher
import re

logger = logging.getLogger(__name__)


class FuzzyMatcher:
    """Utility class for fuzzy string matching."""
    
    @staticmethod
    def levenshtein_distance(s1: str, s2: str) -> int:
        """
        Calculate the Levenshtein distance between two strings.
        
        Args:
            s1: First string
            s2: Second string
            
        Returns:
            Levenshtein distance (minimum number of operations)
        """
        if len(s1) < len(s2):
            return FuzzyMatcher.levenshtein_distance(s2, s1)
        
        if len(s2) == 0:
            return len(s1)
        
        previous_row = list(range(len(s2) + 1))
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]
    
    @staticmethod
    def normalized_levenshtein(s1: str, s2: str) -> float:
        """
        Calculate normalized Levenshtein distance (0-1 scale).
        
        Args:
            s1: First string
            s2: Second string
            
        Returns:
            Normalized distance (0 = identical, 1 = completely different)
        """
        if not s1 and not s2:
            return 0.0
        if not s1 or not s2:
            return 1.0
        
        distance = FuzzyMatcher.levenshtein_distance(s1, s2)
        max_len = max(len(s1), len(s2))
        return distance / max_len
    
    @staticmethod
    def jaro_winkler_similarity(s1: str, s2: str) -> float:
        """
        Calculate Jaro-Winkler similarity between two strings.
        
        Args:
            s1: First string
            s2: Second string
            
        Returns:
            Similarity score (0-1, higher is more similar)
        """
        if not s1 or not s2:
            return 0.0
        
        # Jaro distance
        match_distance = (max(len(s1), len(s2)) // 2) - 1
        if match_distance < 0:
            match_distance = 0
        
        s1_matches = [False] * len(s1)
        s2_matches = [False] * len(s2)
        
        matches = 0
        transpositions = 0
        
        # Find matches
        for i in range(len(s1)):
            start = max(0, i - match_distance)
            end = min(i + match_distance + 1, len(s2))
            
            for j in range(start, end):
                if s2_matches[j]:
                    continue
                if s1[i] != s2[j]:
                    continue
                s1_matches[i] = True
                s2_matches[j] = True
                matches += 1
                break
        
        if matches == 0:
            return 0.0
        
        # Count transpositions
        k = 0
        for i in range(len(s1)):
            if not s1_matches[i]:
                continue
            while not s2_matches[k]:
                k += 1
            if s1[i] != s2[k]:
                transpositions += 1
            k += 1
        
        # Calculate Jaro distance
        jaro = (matches / len(s1) + matches / len(s2) + (matches - transpositions / 2) / matches) / 3
        
        # Apply Winkler modification
        prefix = 0
        for i in range(min(len(s1), len(s2))):
            if s1[i] == s2[i]:
                prefix += 1
            else:
                break
        
        winkler = jaro + (0.1 * prefix * (1 - jaro))
        return min(winkler, 1.0)
    
    @staticmethod
    def sequence_similarity(s1: str, s2: str) -> float:
        """
        Calculate sequence similarity using difflib.
        
        Args:
            s1: First string
            s2: Second string
            
        Returns:
            Similarity ratio (0-1, higher is more similar)
        """
        return SequenceMatcher(None, s1, s2).ratio()
    
    @staticmethod
    def token_based_similarity(s1: str, s2: str) -> float:
        """
        Calculate similarity based on token overlap.
        
        Args:
            s1: First string
            s2: Second string
            
        Returns:
            Token similarity score (0-1)
        """
        # Normalize and tokenize
        def normalize_and_tokenize(text: str) -> List[str]:
            # Convert to lowercase and split on whitespace
            tokens = re.findall(r'\b\w+\b', text.lower())
            return tokens
        
        tokens1 = set(normalize_and_tokenize(s1))
        tokens2 = set(normalize_and_tokenize(s2))
        
        if not tokens1 and not tokens2:
            return 1.0
        if not tokens1 or not tokens2:
            return 0.0
        
        intersection = len(tokens1 & tokens2)
        union = len(tokens1 | tokens2)
        
        return intersection / union
    
    @staticmethod
    def character_ngram_similarity(s1: str, s2: str, n: int = 3) -> float:
        """
        Calculate similarity using character n-grams.
        
        Args:
            s1: First string
            s2: Second string
            n: N-gram size (default: 3 for trigrams)
            
        Returns:
            N-gram similarity score (0-1)
        """
        def get_ngrams(text: str, n: int) -> set:
            ngrams = set()
            for i in range(len(text) - n + 1):
                ngrams.add(text[i:i+n])
            return ngrams
        
        ngrams1 = get_ngrams(s1.lower(), n)
        ngrams2 = get_ngrams(s2.lower(), n)
        
        if not ngrams1 and not ngrams2:
            return 1.0
        if not ngrams1 or not ngrams2:
            return 0.0
        
        intersection = len(ngrams1 & ngrams2)
        union = len(ngrams1 | ngrams2)
        
        return intersection / union
    
    @staticmethod
    def comprehensive_similarity(s1: str, s2: str, weights: Dict[str, float] = None) -> float:
        """
        Calculate comprehensive similarity using multiple algorithms.
        
        Args:
            s1: First string
            s2: Second string
            weights: Dictionary of algorithm weights (optional)
            
        Returns:
            Weighted similarity score (0-1)
        """
        if weights is None:
            weights = {
                'levenshtein': 0.2,
                'jaro_winkler': 0.3,
                'sequence': 0.2,
                'token': 0.2,
                'ngram': 0.1
            }
        
        # Calculate individual similarities
        similarities = {
            'levenshtein': 1 - FuzzyMatcher.normalized_levenshtein(s1, s2),
            'jaro_winkler': FuzzyMatcher.jaro_winkler_similarity(s1, s2),
            'sequence': FuzzyMatcher.sequence_similarity(s1, s2),
            'token': FuzzyMatcher.token_based_similarity(s1, s2),
            'ngram': FuzzyMatcher.character_ngram_similarity(s1, s2)
        }
        
        # Calculate weighted average
        total_weight = sum(weights.values())
        weighted_sum = sum(similarities[alg] * weights[alg] for alg in weights)
        
        return weighted_sum / total_weight if total_weight > 0 else 0.0


def get_fuzzy_match_score(extracted: str, ground_truth: str, method: str = 'comprehensive') -> float:
    """
    Get fuzzy match score using specified method.
    
    Args:
        extracted: Extracted text
        ground_truth: Ground truth text
        method: Matching method ('levenshtein', 'jaro_winkler', 'sequence', 'token', 'ngram', 'comprehensive')
        
    Returns:
        Similarity score (0-1, higher is more similar)
    """
    matcher = FuzzyMatcher()
    
    if method == 'levenshtein':
        return 1 - matcher.normalized_levenshtein(extracted, ground_truth)
    elif method == 'jaro_winkler':
        return matcher.jaro_winkler_similarity(extracted, ground_truth)
    elif method == 'sequence':
        return matcher.sequence_similarity(extracted, ground_truth)
    elif method == 'token':
        return matcher.token_based_similarity(extracted, ground_truth)
    elif method == 'ngram':
        return matcher.character_ngram_similarity(extracted, ground_truth)
    elif method == 'comprehensive':
        return matcher.comprehensive_similarity(extracted, ground_truth)
    else:
        logger.warning(f"Unknown method '{method}', using comprehensive")
        return matcher.comprehensive_similarity(extracted, ground_truth)
