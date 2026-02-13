from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Set
import re
from collections import Counter
import math

@dataclass(slots=True)
class RougeConfig:
    use_stemming: bool = False
    remove_stopwords: bool = True
    beta: float = 1.0  # F-score beta parameter

class RougeEvaluator:
    """ROUGE (Recall-Oriented Understudy for Gisting Evaluation) implementation."""
    
    def __init__(self, cfg: RougeConfig | None = None):
        self.cfg = cfg or RougeConfig()
        self.stopwords = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
            'of', 'with', 'by', 'from', 'up', 'about', 'into', 'through', 'during',
            'before', 'after', 'above', 'below', 'between', 'among', 'while', 'upon',
            'within', 'without', 'under', 'over', 'across', 'along', 'against',
            'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had',
            'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might',
            'must', 'shall', 'can', 'cannot', 'i', 'you', 'he', 'she', 'it', 'we',
            'they', 'them', 'their', 'this', 'that', 'these', 'those'
        }
    
    def _preprocess_text(self, text: str) -> List[str]:
        """Preprocess text into tokens."""
        # Convert to lowercase and split
        text = text.lower()
        # Remove punctuation and split
        text = re.sub(r'[^\w\s]', ' ', text)
        tokens = text.split()
        
        # Remove stopwords if configured
        if self.cfg.remove_stopwords:
            tokens = [token for token in tokens if token not in self.stopwords]
            
        return tokens
    
    def _get_ngrams(self, tokens: List[str], n: int) -> List[str]:
        """Extract n-grams from tokens."""
        if len(tokens) < n:
            return []
        return [' '.join(tokens[i:i+n]) for i in range(len(tokens) - n + 1)]
    
    def rouge_n(self, candidate: str, reference: str, n: int = 1) -> Dict[str, float]:
        """Calculate ROUGE-N scores."""
        candidate_tokens = self._preprocess_text(candidate)
        reference_tokens = self._preprocess_text(reference)
        
        candidate_ngrams = self._get_ngrams(candidate_tokens, n)
        reference_ngrams = self._get_ngrams(reference_tokens, n)
        
        if not reference_ngrams:
            return {'precision': 0.0, 'recall': 0.0, 'f_score': 0.0}
        
        if not candidate_ngrams:
            return {'precision': 0.0, 'recall': 0.0, 'f_score': 0.0}
        
        # Count overlapping n-grams
        candidate_counter = Counter(candidate_ngrams)
        reference_counter = Counter(reference_ngrams)
        
        overlap = 0
        for ngram in candidate_counter:
            overlap += min(candidate_counter[ngram], reference_counter[ngram])
        
        # Calculate precision, recall, and F-score
        precision = overlap / len(candidate_ngrams)
        recall = overlap / len(reference_ngrams)
        
        if precision + recall == 0:
            f_score = 0.0
        else:
            beta_squared = self.cfg.beta ** 2
            f_score = (1 + beta_squared) * precision * recall / (beta_squared * precision + recall)
        
        return {
            'precision': precision,
            'recall': recall,
            'f_score': f_score
        }
    
    def rouge_1(self, candidate: str, reference: str) -> Dict[str, float]:
        """Calculate ROUGE-1 (unigram) scores."""
        return self.rouge_n(candidate, reference, n=1)
    
    def rouge_2(self, candidate: str, reference: str) -> Dict[str, float]:
        """Calculate ROUGE-2 (bigram) scores."""
        return self.rouge_n(candidate, reference, n=2)
    
    def rouge_l(self, candidate: str, reference: str) -> Dict[str, float]:
        """Calculate ROUGE-L (Longest Common Subsequence) scores."""
        candidate_tokens = self._preprocess_text(candidate)
        reference_tokens = self._preprocess_text(reference)
        
        if not candidate_tokens or not reference_tokens:
            return {'precision': 0.0, 'recall': 0.0, 'f_score': 0.0}
        
        # Calculate LCS length
        lcs_length = self._lcs_length(candidate_tokens, reference_tokens)
        
        # Calculate precision, recall, and F-score
        precision = lcs_length / len(candidate_tokens)
        recall = lcs_length / len(reference_tokens)
        
        if precision + recall == 0:
            f_score = 0.0
        else:
            beta_squared = self.cfg.beta ** 2
            f_score = (1 + beta_squared) * precision * recall / (beta_squared * precision + recall)
        
        return {
            'precision': precision,
            'recall': recall,
            'f_score': f_score
        }
    
    def _lcs_length(self, seq1: List[str], seq2: List[str]) -> int:
        """Calculate the length of the Longest Common Subsequence."""
        m, n = len(seq1), len(seq2)
        
        # Create a DP table
        dp = [[0] * (n + 1) for _ in range(m + 1)]
        
        # Fill the DP table
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if seq1[i-1] == seq2[j-1]:
                    dp[i][j] = dp[i-1][j-1] + 1
                else:
                    dp[i][j] = max(dp[i-1][j], dp[i][j-1])
        
        return dp[m][n]
    
    def rouge_w(self, candidate: str, reference: str, weight: float = 1.2) -> Dict[str, float]:
        """Calculate ROUGE-W (Weighted Longest Common Subsequence) scores."""
        candidate_tokens = self._preprocess_text(candidate)
        reference_tokens = self._preprocess_text(reference)
        
        if not candidate_tokens or not reference_tokens:
            return {'precision': 0.0, 'recall': 0.0, 'f_score': 0.0}
        
        # ROUGE-W: Weighted Longest Common Subsequence
        wlcs_score = self._weighted_lcs(candidate_tokens, reference_tokens, weight)
        
        # CORRECT NORMALIZATION: Max possible WLCS is the length of sequence
        # NOT weight^length (that's mathematically wrong!)
        # WLCS normalizes by theoretical maximum weighted score for perfect match
        
        # For WLCS, max score = sum of weights for all positions
        # Approximation: for long sequences, this approaches length * weight
        max_wlcs_candidate = len(candidate_tokens) * weight if candidate_tokens else 1.0
        max_wlcs_reference = len(reference_tokens) * weight if reference_tokens else 1.0
        
        precision = wlcs_score / max_wlcs_candidate if max_wlcs_candidate > 0 else 0.0
        recall = wlcs_score / max_wlcs_reference if max_wlcs_reference > 0 else 0.0
        
        if precision + recall == 0:
            f_score = 0.0
        else:
            beta_squared = self.cfg.beta ** 2
            f_score = (1 + beta_squared) * precision * recall / (beta_squared * precision + recall)
        
        return {
            'precision': precision,
            'recall': recall,
            'f_score': f_score
        }
    
    def _weighted_lcs(self, seq1: List[str], seq2: List[str], weight: float) -> float:
        """Calculate weighted LCS score."""
        # Simplified implementation - in practice, this would consider consecutive matches
        lcs_length = self._lcs_length(seq1, seq2)
        return float(lcs_length * weight)
    
    def evaluate_all(self, candidate: str, reference: str) -> Dict[str, Dict[str, float]]:
        """Calculate all ROUGE metrics."""
        return {
            'rouge_1': self.rouge_1(candidate, reference),
            'rouge_2': self.rouge_2(candidate, reference),
            'rouge_l': self.rouge_l(candidate, reference),
            'rouge_w': self.rouge_w(candidate, reference)
        }
    
    def evaluate_multi_reference(self, candidate: str, references: List[str]) -> Dict[str, Dict[str, float]]:
        """Evaluate against multiple reference summaries."""
        if not references:
            return {}
            
        # Calculate scores for each reference and take the maximum
        all_scores = {}
        
        for metric in ['rouge_1', 'rouge_2', 'rouge_l', 'rouge_w']:
            best_scores = {'precision': 0.0, 'recall': 0.0, 'f_score': 0.0}
            
            for reference in references:
                if metric == 'rouge_1':
                    scores = self.rouge_1(candidate, reference)
                elif metric == 'rouge_2':
                    scores = self.rouge_2(candidate, reference)
                elif metric == 'rouge_l':
                    scores = self.rouge_l(candidate, reference)
                elif metric == 'rouge_w':
                    scores = self.rouge_w(candidate, reference)
                
                # Take maximum scores
                for key in best_scores:
                    best_scores[key] = max(best_scores[key], scores[key])
            
            all_scores[metric] = best_scores
        
        return all_scores
