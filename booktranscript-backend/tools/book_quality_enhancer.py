#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Book Quality Enhancer - Tool to improve text processing scores for books
Addresses the main issues causing low evaluation scores:
- Poor capitalization (0.22 → target 0.80+)
- High sentence redundancy (0.002 → target 0.60+)
- Non-redundancy issues (0.57 → target 0.75+)
"""

import re
import html
import numpy as np
from typing import List, Dict, Set, Tuple, Optional
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
import nltk
from nltk.tokenize import sent_tokenize
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import hashlib

# Download required NLTK data
try:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
except:
    pass

@dataclass
class QualityConfig:
    """Configuration for quality enhancement"""
    min_sentence_length: int = 60
    max_sentence_length: int = 280
    target_capitalization_rate: float = 0.85
    max_similarity_threshold: float = 0.75
    min_words_per_sentence: int = 8
    max_words_per_sentence: int = 45
    redundancy_window_size: int = 20
    topic_coherence_weight: float = 0.3

class BookQualityEnhancer:
    """Enhanced text processor specifically for improving book analysis scores"""
    
    def __init__(self, config: Optional[QualityConfig] = None):
        self.config = config or QualityConfig()
        self.sentence_cache: Set[str] = set()
        self.topic_keywords: List[str] = []
        
        # Improved regex patterns
        self.chapter_pattern = re.compile(r'^(Chapter|CHAPTER)\s+\d+', re.MULTILINE)
        self.heading_pattern = re.compile(r'^[A-Z][A-Za-z\s]+$', re.MULTILINE)
        self.code_block_pattern = re.compile(r'```[\s\S]*?```|`[^`]+`')
        self.formula_pattern = re.compile(r'\$[^$]+\$|\\\([^)]+\\\)')
        
        # Enhanced abbreviations list for better sentence splitting
        self.abbreviations = {
            'dr', 'mr', 'mrs', 'ms', 'prof', 'inc', 'ltd', 'corp', 'co',
            'vs', 'etc', 'e.g', 'i.e', 'fig', 'eq', 'ch', 'sec', 'dept',
            'univ', 'st', 'ave', 'blvd', 'vol', 'no', 'pp', 'pg', 'ed',
            'w.r.t', 'np', 'pd', 'tf', 'cv', 'ml', 'ai', 'api', 'cpu',
            'gpu', 'ram', 'os', 'url', 'http', 'https', 'www'
        }
    
    def enhance_capitalization(self, text: str) -> str:
        """Fix capitalization issues that are hurting the score"""
        if not text.strip():
            return text
            
        # Split into sentences more carefully
        sentences = self._smart_sentence_split(text)
        fixed_sentences = []
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            # Ensure first character is capitalized
            if sentence[0].islower():
                sentence = sentence[0].upper() + sentence[1:]
            
            # Fix capitalization after periods that aren't abbreviations
            words = sentence.split()
            fixed_words = []
            
            for i, word in enumerate(words):
                if i > 0 and fixed_words:
                    prev_word = fixed_words[-1]
                    # If previous word ended with period and isn't abbreviation
                    if (prev_word.endswith('.') and 
                        prev_word.lower().rstrip('.') not in self.abbreviations and
                        word[0].islower()):
                        word = word[0].upper() + word[1:]
                
                # Capitalize proper nouns and important terms
                if self._should_capitalize(word):
                    word = word.capitalize()
                    
                fixed_words.append(word)
            
            fixed_sentence = ' '.join(fixed_words)
            
            # Ensure proper sentence ending
            if not fixed_sentence.endswith(('.', '!', '?', '…')):
                fixed_sentence += '.'
                
            fixed_sentences.append(fixed_sentence)
        
        return ' '.join(fixed_sentences)
    
    def _should_capitalize(self, word: str) -> bool:
        """Determine if a word should be capitalized"""
        # Technical terms, programming languages, frameworks
        tech_terms = {
            'python', 'java', 'javascript', 'numpy', 'pandas', 'tensorflow',
            'pytorch', 'sklearn', 'matplotlib', 'opencv', 'api', 'json',
            'html', 'css', 'sql', 'xml', 'http', 'https', 'url', 'gpu',
            'cpu', 'ram', 'ide', 'gui', 'cli', 'os', 'ai', 'ml', 'dl',
            'cnn', 'rnn', 'lstm', 'gru', 'bert', 'gpt', 'nlp'
        }
        
        clean_word = re.sub(r'[^\w]', '', word.lower())
        return clean_word in tech_terms
    
    def _smart_sentence_split(self, text: str) -> List[str]:
        """Improved sentence splitting that handles abbreviations"""
        # Use NLTK if available, with fallback
        try:
            sentences = sent_tokenize(text)
        except:
            # Fallback to regex-based splitting
            sentences = self._regex_sentence_split(text)
        
        return [s.strip() for s in sentences if s.strip()]
    
    def _regex_sentence_split(self, text: str) -> List[str]:
        """Regex-based sentence splitting with abbreviation handling"""
        # Replace abbreviations temporarily
        protected_text = text
        protection_map = {}
        
        for abbr in self.abbreviations:
            pattern = rf'\b{re.escape(abbr)}\.'
            matches = re.finditer(pattern, protected_text, re.IGNORECASE)
            for match in matches:
                placeholder = f"__ABBR_{len(protection_map)}__"
                protection_map[placeholder] = match.group()
                protected_text = protected_text.replace(match.group(), placeholder, 1)
        
        # Split on sentence boundaries
        sentence_pattern = r'(?<=[.!?])\s+(?=[A-Z])'
        sentences = re.split(sentence_pattern, protected_text)
        
        # Restore abbreviations
        restored_sentences = []
        for sentence in sentences:
            for placeholder, original in protection_map.items():
                sentence = sentence.replace(placeholder, original)
            restored_sentences.append(sentence)
        
        return restored_sentences
    
    def reduce_redundancy(self, sentences: List[str]) -> List[str]:
        """Remove redundant sentences to improve non-redundancy score"""
        if len(sentences) <= 1:
            return sentences
        
        # Create sentence vectors for similarity comparison
        vectorizer = TfidfVectorizer(
            stop_words='english',
            ngram_range=(1, 2),
            max_features=1000,
            min_df=1
        )
        
        try:
            sentence_vectors = vectorizer.fit_transform(sentences)
            similarity_matrix = cosine_similarity(sentence_vectors)
        except:
            # Fallback to simple string comparison
            return self._simple_deduplication(sentences)
        
        # Mark sentences for removal based on similarity
        to_remove = set()
        for i in range(len(sentences)):
            for j in range(i + 1, len(sentences)):
                similarity = similarity_matrix[i, j]
                if similarity > self.config.max_similarity_threshold:
                    # Keep the longer, more informative sentence
                    if len(sentences[i]) < len(sentences[j]):
                        to_remove.add(i)
                    else:
                        to_remove.add(j)
        
        # Return non-redundant sentences
        unique_sentences = [
            sentences[i] for i in range(len(sentences)) 
            if i not in to_remove
        ]
        
        return unique_sentences
    
    def _simple_deduplication(self, sentences: List[str]) -> List[str]:
        """Fallback deduplication using string hashing"""
        seen_hashes = set()
        unique_sentences = []
        
        for sentence in sentences:
            # Create hash of normalized sentence
            normalized = re.sub(r'\s+', ' ', sentence.lower().strip())
            sentence_hash = hashlib.md5(normalized.encode()).hexdigest()
            
            if sentence_hash not in seen_hashes:
                seen_hashes.add(sentence_hash)
                unique_sentences.append(sentence)
        
        return unique_sentences
    
    def improve_sentence_quality(self, sentences: List[str]) -> List[str]:
        """Filter and improve sentence quality"""
        improved = []
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            # Check length constraints
            word_count = len(sentence.split())
            char_count = len(sentence)
            
            if (word_count < self.config.min_words_per_sentence or
                word_count > self.config.max_words_per_sentence or
                char_count < self.config.min_sentence_length or
                char_count > self.config.max_sentence_length):
                continue
            
            # Check for proper sentence structure
            if not self._has_proper_structure(sentence):
                continue
            
            # Apply quality improvements
            enhanced_sentence = self._enhance_sentence_structure(sentence)
            if enhanced_sentence:
                improved.append(enhanced_sentence)
        
        return improved
    
    def _has_proper_structure(self, sentence: str) -> bool:
        """Check if sentence has proper structure"""
        # Must start with capital letter or number
        if not (sentence[0].isupper() or sentence[0].isdigit()):
            return False
        
        # Must end with proper punctuation
        if not sentence.rstrip().endswith(('.', '!', '?', '…')):
            return False
        
        # Must have reasonable alpha character ratio
        alpha_chars = sum(1 for c in sentence if c.isalpha())
        if alpha_chars / len(sentence) < 0.6:
            return False
        
        return True
    
    def _enhance_sentence_structure(self, sentence: str) -> Optional[str]:
        """Enhance individual sentence structure"""
        # Remove excessive whitespace
        sentence = re.sub(r'\s+', ' ', sentence.strip())
        
        # Fix punctuation spacing
        sentence = re.sub(r'\s+([,.!?;:])', r'\1', sentence)
        sentence = re.sub(r'([,.!?;:])\s*', r'\1 ', sentence)
        
        # Fix parentheses and brackets spacing
        sentence = re.sub(r'\s*([()[\]{}])\s*', r'\1', sentence)
        
        # Ensure proper sentence ending
        if not sentence.rstrip().endswith(('.', '!', '?', '…')):
            sentence = sentence.rstrip() + '.'
        
        return sentence.strip()
    
    def detect_book_structure(self, text: str) -> Dict[str, List[Tuple[int, str]]]:
        """Detect book structure elements"""
        structure = {
            'chapters': [],
            'headings': [],
            'code_blocks': [],
            'formulas': []
        }
        
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
            
            # Detect chapters
            if self.chapter_pattern.match(line):
                structure['chapters'].append((i, line))
            
            # Detect headings
            elif (len(line) < 100 and 
                  line.isupper() and 
                  len(line.split()) <= 8):
                structure['headings'].append((i, line))
            
            # Detect code blocks
            elif self.code_block_pattern.search(line):
                structure['code_blocks'].append((i, line))
            
            # Detect formulas
            elif self.formula_pattern.search(line):
                structure['formulas'].append((i, line))
        
        return structure
    
    def process_book_chunk(self, text: str, chunk_type: str = 'mixed') -> Dict[str, any]:
        """Process a book chunk with quality enhancements"""
        if not text.strip():
            return {
                'enhanced_text': '',
                'sentences': [],
                'quality_metrics': {},
                'improvements': []
            }
        
        improvements = []
        
        # Step 1: Enhance capitalization
        original_text = text
        enhanced_text = self.enhance_capitalization(text)
        if enhanced_text != original_text:
            improvements.append('capitalization_fixed')
        
        # Step 2: Split into sentences
        sentences = self._smart_sentence_split(enhanced_text)
        original_count = len(sentences)
        
        # Step 3: Improve sentence quality
        sentences = self.improve_sentence_quality(sentences)
        if len(sentences) < original_count:
            improvements.append('low_quality_sentences_removed')
        
        # Step 4: Reduce redundancy
        unique_sentences = self.reduce_redundancy(sentences)
        if len(unique_sentences) < len(sentences):
            improvements.append('redundant_sentences_removed')
        
        # Step 5: Calculate quality metrics
        quality_metrics = self._calculate_quality_metrics(unique_sentences)
        
        # Step 6: Final text assembly
        final_text = ' '.join(unique_sentences)
        
        return {
            'enhanced_text': final_text,
            'sentences': unique_sentences,
            'quality_metrics': quality_metrics,
            'improvements': improvements,
            'original_sentence_count': original_count,
            'final_sentence_count': len(unique_sentences)
        }
    
    def _calculate_quality_metrics(self, sentences: List[str]) -> Dict[str, float]:
        """Calculate quality metrics for processed sentences"""
        if not sentences:
            return {}
        
        metrics = {}
        
        # Capitalization rate
        properly_capitalized = sum(
            1 for s in sentences 
            if s and s[0].isupper()
        )
        metrics['capitalization_rate'] = properly_capitalized / len(sentences)
        
        # Average sentence length
        total_chars = sum(len(s) for s in sentences)
        metrics['avg_sentence_length'] = total_chars / len(sentences)
        
        # Word count distribution
        word_counts = [len(s.split()) for s in sentences]
        metrics['avg_words_per_sentence'] = np.mean(word_counts)
        metrics['word_count_std'] = np.std(word_counts)
        
        # Punctuation compliance
        proper_endings = sum(
            1 for s in sentences 
            if s.rstrip().endswith(('.', '!', '?', '…'))
        )
        metrics['punctuation_rate'] = proper_endings / len(sentences)
        
        return metrics


# Usage example and testing
if __name__ == "__main__":
    # Example usage
    enhancer = BookQualityEnhancer()
    
    sample_text = """
    this is a poorly formatted text. it has bad capitalization and redundant content.
    This sentence is repeated. this sentence is repeated again. 
    here's another sentence with poor formatting   .
    python is a programming language. PYTHON is used for data science.
    """
    
    result = enhancer.process_book_chunk(sample_text)
    
    print("Original issues found:")
    print(f"- Improvements applied: {result['improvements']}")
    print(f"- Sentence count: {result['original_sentence_count']} → {result['final_sentence_count']}")
    print(f"- Quality metrics: {result['quality_metrics']}")
    print(f"\nEnhanced text:\n{result['enhanced_text']}")