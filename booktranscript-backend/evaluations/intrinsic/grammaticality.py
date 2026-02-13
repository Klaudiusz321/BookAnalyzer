from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict
import re

@dataclass(slots=True)
class GrammaticalityConfig:
    min_sentence_length: int = 3
    max_sentence_length: int = 50
    capitalization_weight: float = 0.2
    punctuation_weight: float = 0.3
    sentence_structure_weight: float = 0.5

class GrammaticalityEvaluator:
    """Evaluates grammaticality of text using heuristic rules."""
    
    def __init__(self, cfg: GrammaticalityConfig | None = None):
        self.cfg = cfg or GrammaticalityConfig()
        
    def check_capitalization(self, text: str) -> float:
        """Check proper capitalization patterns."""
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return 0.0
            
        properly_capitalized = 0
        for sentence in sentences:
            if sentence and sentence[0].isupper():
                properly_capitalized += 1
                
        return properly_capitalized / len(sentences)
    
    def check_punctuation(self, text: str) -> float:
        """Check proper punctuation usage."""
        # Count sentences ending with proper punctuation
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return 0.0
            
        # Check if text ends with punctuation
        ends_with_punctuation = text.strip()[-1] in '.!?' if text.strip() else False
        
        # Check for excessive punctuation
        excessive_punct = len(re.findall(r'[.!?]{2,}', text))
        
        # Basic scoring
        score = 1.0 if ends_with_punctuation else 0.8
        score -= min(excessive_punct * 0.1, 0.3)
        
        return max(score, 0.0)
    
    def check_sentence_structure(self, text: str) -> float:
        """Check basic sentence structure quality."""
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return 0.0
            
        valid_sentences = 0
        for sentence in sentences:
            words = sentence.split()
            word_count = len(words)
            
            # Check sentence length
            if self.cfg.min_sentence_length <= word_count <= self.cfg.max_sentence_length:
                valid_sentences += 1
            
        return valid_sentences / len(sentences)
    
    def check_word_repetition(self, text: str) -> float:
        """Check for excessive word repetition."""
        words = text.lower().split()
        if len(words) <= 3:
            return 1.0
            
        word_counts = {}
        for word in words:
            word_counts[word] = word_counts.get(word, 0) + 1
            
        # Penalize excessive repetition
        max_repetition = max(word_counts.values())
        repetition_ratio = max_repetition / len(words)
        
        # Good if repetition is under 20%
        if repetition_ratio <= 0.2:
            return 1.0
        else:
            return max(1.0 - (repetition_ratio - 0.2) * 2, 0.0)
    
    def evaluate(self, text: str) -> Dict[str, float]:
        """Evaluate grammaticality returning detailed metrics."""
        if not text.strip():
            return {
                'capitalization_score': 0.0,
                'punctuation_score': 0.0,
                'sentence_structure_score': 0.0,
                'word_repetition_score': 0.0,
                'overall_grammaticality': 0.0
            }
        
        cap_score = self.check_capitalization(text)
        punct_score = self.check_punctuation(text)
        struct_score = self.check_sentence_structure(text)
        rep_score = self.check_word_repetition(text)
        
        overall = (
            cap_score * self.cfg.capitalization_weight +
            punct_score * self.cfg.punctuation_weight +
            struct_score * self.cfg.sentence_structure_weight +
            rep_score * 0.1  # Small weight for repetition
        )
        
        return {
            'capitalization_score': cap_score,
            'punctuation_score': punct_score,
            'sentence_structure_score': struct_score,
            'word_repetition_score': rep_score,
            'overall_grammaticality': overall
        }
