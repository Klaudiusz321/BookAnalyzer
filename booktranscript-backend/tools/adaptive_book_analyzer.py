#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Adaptive Book Analyzer - Universal system that automatically detects book types
and adapts processing strategies for optimal performance across different domains.

Handles:
- Programming books (code-heavy)
- Physics/Math books (equation-heavy) 
- Literature books (text-heavy)
- Mixed technical books
- And any other book type automatically
"""

import re
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from collections import Counter, defaultdict
from pathlib import Path


@dataclass
class BookCharacteristics:
    """Detected characteristics of a book"""
    book_type: str  # 'programming', 'physics', 'literature', 'technical', 'mixed'
    confidence: float  # 0.0 to 1.0
    
    # Content distribution
    code_ratio: float = 0.0
    equation_ratio: float = 0.0
    text_ratio: float = 0.0
    figure_ratio: float = 0.0
    
    # Complexity indicators
    avg_sentence_length: float = 0.0
    technical_term_density: float = 0.0
    symbol_density: float = 0.0
    
    # Structure indicators
    has_clear_chapters: bool = False
    has_exercises: bool = False
    has_references: bool = False
    
    # Quality indicators
    estimated_ocr_quality: float = 0.0
    text_cleanliness: float = 0.0


@dataclass
class AdaptiveConfig:
    """Configuration that adapts based on book characteristics"""
    # Text cleaning
    preserve_equations: bool = True
    preserve_code_blocks: bool = True
    equation_cleanup_mode: str = 'preserve'  # 'preserve', 'simplify', 'remove'
    
    # Chunking strategy
    chunk_by_equations: bool = False
    respect_figure_boundaries: bool = True
    adaptive_chunk_size: bool = True
    
    # Quality enhancement
    equation_aware_capitalization: bool = True
    preserve_mathematical_notation: bool = True
    technical_term_preservation: bool = True
    
    # Evaluation adjustments
    adjusted_redundancy_threshold: float = 0.7
    adjusted_coherence_threshold: float = 0.3
    context_aware_evaluation: bool = True


class UniversalBookDetector:
    """Detects book type and characteristics automatically"""
    
    def __init__(self):
        # Patterns for different content types
        self.code_patterns = [
            re.compile(r'^\s*(def|class|import|from|if|for|while)\s+', re.M),
            re.compile(r'[{}()\[\];]'),
            re.compile(r'print\s*\(|return\s+|\.append\(|\.join\('),
            re.compile(r'==|!=|<=|>=|&&|\|\||::'),
        ]
        
        self.equation_patterns = [
            re.compile(r'\$[^$]+\$|\\\([^)]+\\\)'),  # LaTeX math
            re.compile(r'\\[a-zA-Z]+\{[^}]*\}'),     # LaTeX commands
            re.compile(r'[∫∑∏∂∇αβγδεθλμπσφψω]'),      # Mathematical symbols
            re.compile(r'[=≈≠≤≥±∞∀∃∈∉⊂⊆]'),          # Mathematical operators
            re.compile(r'\b\d+\s*[×·]\s*\d+|\d+\^\d+|\d+/\d+'),  # Mathematical expressions
            re.compile(r'\b(?:sin|cos|tan|log|ln|exp|sqrt|lim|max|min)\s*\('),  # Math functions
        ]
        
        self.figure_patterns = [
            re.compile(r'(?:Figure|Fig\.?|Table|Equation|Eq\.?)\s+\d+', re.I),
            re.compile(r'\(see\s+(?:figure|fig|table|equation)\s+\d+\)', re.I),
            re.compile(r'as\s+shown\s+in\s+(?:figure|fig)\s+\d+', re.I),
        ]
        
        # Technical domain indicators
        self.domain_indicators = {
            'programming': [
                'python', 'java', 'javascript', 'code', 'algorithm', 'function',
                'variable', 'loop', 'array', 'object', 'class', 'method',
                'programming', 'software', 'development', 'debugging'
            ],
            'physics': [
                'physics', 'quantum', 'mechanics', 'thermodynamics', 'relativity',
                'electromagnetic', 'particle', 'wave', 'energy', 'momentum',
                'force', 'acceleration', 'velocity', 'frequency', 'amplitude'
            ],
            'mathematics': [
                'theorem', 'proof', 'lemma', 'corollary', 'proposition',
                'integral', 'derivative', 'matrix', 'vector', 'algebra',
                'calculus', 'topology', 'geometry', 'statistics', 'probability'
            ],
            'chemistry': [
                'molecule', 'atom', 'bond', 'reaction', 'catalyst', 'compound',
                'element', 'periodic', 'chemical', 'organic', 'inorganic'
            ],
            'biology': [
                'cell', 'protein', 'dna', 'rna', 'gene', 'evolution',
                'organism', 'species', 'tissue', 'organ', 'biological'
            ]
        }
    
    def analyze_content_sample(self, text_sample: str, max_length: int = 10000) -> Dict[str, float]:
        """Analyze a sample of text to determine content characteristics"""
        # Limit sample size for efficiency
        sample = text_sample[:max_length]
        total_chars = len(sample)
        
        if total_chars == 0:
            return {'code': 0.0, 'equations': 0.0, 'figures': 0.0, 'text': 0.0}
        
        # Count different content types
        code_matches = sum(len(pattern.findall(sample)) for pattern in self.code_patterns)
        equation_matches = sum(len(pattern.findall(sample)) for pattern in self.equation_patterns)
        figure_matches = sum(len(pattern.findall(sample)) for pattern in self.figure_patterns)
        
        # Calculate ratios
        code_ratio = min(1.0, code_matches / (total_chars / 100))
        equation_ratio = min(1.0, equation_matches / (total_chars / 200))
        figure_ratio = min(1.0, figure_matches / (total_chars / 500))
        text_ratio = max(0.0, 1.0 - code_ratio - equation_ratio - figure_ratio)
        
        return {
            'code': code_ratio,
            'equations': equation_ratio,
            'figures': figure_ratio,
            'text': text_ratio
        }
    
    def detect_domain(self, text_sample: str) -> Dict[str, float]:
        """Detect the academic/technical domain of the book"""
        text_lower = text_sample.lower()
        domain_scores = {}
        
        for domain, keywords in self.domain_indicators.items():
            score = sum(text_lower.count(keyword) for keyword in keywords)
            # Normalize by text length and keyword count
            domain_scores[domain] = score / (len(text_sample) / 1000) / len(keywords)
        
        return domain_scores
    
    def analyze_text_quality(self, text_sample: str) -> Dict[str, float]:
        """Analyze text quality indicators"""
        if not text_sample:
            return {'ocr_quality': 0.0, 'cleanliness': 0.0, 'symbol_density': 0.0}
        
        # OCR quality indicators
        weird_chars = len(re.findall(r'[^\w\s\.\,\!\?\:\;\-\(\)\[\]\{\}\'\"=<>+\-*/\\$%@#&|`~]', text_sample))
        ocr_quality = max(0.0, 1.0 - (weird_chars / len(text_sample)) * 10)
        
        # Text cleanliness
        lines = text_sample.split('\n')
        clean_lines = sum(1 for line in lines if len(line.strip()) > 10)
        cleanliness = clean_lines / max(1, len(lines))
        
        # Symbol density
        symbols = len(re.findall(r'[^\w\s]', text_sample))
        symbol_density = symbols / len(text_sample)
        
        return {
            'ocr_quality': ocr_quality,
            'cleanliness': cleanliness,
            'symbol_density': symbol_density
        }
    
    def analyze_structure(self, text_sample: str) -> Dict[str, bool]:
        """Analyze structural elements of the book"""
        text_lower = text_sample.lower()
        
        return {
            'has_clear_chapters': bool(re.search(r'chapter\s+\d+|part\s+[ivx]+', text_lower)),
            'has_exercises': bool(re.search(r'exercise|problem|homework|solution', text_lower)),
            'has_references': bool(re.search(r'references|bibliography|works cited', text_lower))
        }
    
    def detect_book_characteristics(self, chunks: List[Dict]) -> BookCharacteristics:
        """Analyze chunks to determine book characteristics"""
        if not chunks:
            return BookCharacteristics(book_type='unknown', confidence=0.0)
        
        # Combine text from multiple chunks for analysis
        sample_texts = []
        total_text = ""
        
        # Sample from different parts of the book
        sample_indices = [0, len(chunks)//4, len(chunks)//2, 3*len(chunks)//4, -1]
        for i in sample_indices:
            if 0 <= i < len(chunks):
                chunk_text = chunks[i].get('text', '')
                sample_texts.append(chunk_text)
                total_text += chunk_text + "\n"
        
        # Limit total sample size
        if len(total_text) > 50000:
            total_text = total_text[:25000] + total_text[-25000:]
        
        # Analyze content distribution
        content_analysis = self.analyze_content_sample(total_text)
        
        # Analyze domain
        domain_scores = self.detect_domain(total_text)
        
        # Analyze text quality
        quality_analysis = self.analyze_text_quality(total_text)
        
        # Analyze structure
        structure_analysis = self.analyze_structure(total_text)
        
        # Calculate sentence statistics
        sentences = re.split(r'[.!?]+', total_text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
        avg_sentence_length = np.mean([len(s.split()) for s in sentences]) if sentences else 0
        
        # Determine book type and confidence
        book_type, confidence = self._determine_book_type(content_analysis, domain_scores)
        
        # Calculate technical term density
        technical_terms = sum(domain_scores.values())
        
        return BookCharacteristics(
            book_type=book_type,
            confidence=confidence,
            code_ratio=content_analysis['code'],
            equation_ratio=content_analysis['equations'],
            text_ratio=content_analysis['text'],
            figure_ratio=content_analysis['figures'],
            avg_sentence_length=avg_sentence_length,
            technical_term_density=technical_terms,
            symbol_density=quality_analysis['symbol_density'],
            has_clear_chapters=structure_analysis['has_clear_chapters'],
            has_exercises=structure_analysis['has_exercises'],
            has_references=structure_analysis['has_references'],
            estimated_ocr_quality=quality_analysis['ocr_quality'],
            text_cleanliness=quality_analysis['cleanliness']
        )
    
    def _determine_book_type(self, content_analysis: Dict[str, float], 
                           domain_scores: Dict[str, float]) -> Tuple[str, float]:
        """Determine book type and confidence based on analysis"""
        
        # Find dominant content type
        dominant_content = max(content_analysis, key=content_analysis.get)
        content_confidence = content_analysis[dominant_content]
        
        # Find dominant domain
        dominant_domain = max(domain_scores, key=domain_scores.get) if domain_scores else 'general'
        domain_confidence = domain_scores.get(dominant_domain, 0.0)
        
        # Determine book type based on content and domain
        if content_analysis['code'] > 0.3:
            book_type = 'programming'
            confidence = content_analysis['code'] * 0.7 + domain_scores.get('programming', 0) * 0.3
        elif content_analysis['equations'] > 0.2:
            if domain_scores.get('physics', 0) > domain_scores.get('mathematics', 0):
                book_type = 'physics'
            else:
                book_type = 'mathematics'
            confidence = content_analysis['equations'] * 0.6 + domain_confidence * 0.4
        elif dominant_domain in ['chemistry', 'biology']:
            book_type = dominant_domain
            confidence = domain_confidence * 0.8 + content_confidence * 0.2
        elif content_analysis['text'] > 0.7 and domain_confidence < 0.1:
            book_type = 'literature'
            confidence = content_analysis['text'] * 0.5 + (1.0 - domain_confidence) * 0.5
        else:
            book_type = 'technical'
            confidence = max(content_confidence, domain_confidence)
        
        # Adjust confidence based on mixed content
        content_entropy = -sum(p * np.log(p + 1e-9) for p in content_analysis.values())
        if content_entropy > 1.0:  # High entropy = mixed content
            book_type = 'mixed'
            confidence *= 0.8
        
        return book_type, min(1.0, confidence)


class AdaptiveBookProcessor:
    """Processes books using strategies adapted to their characteristics"""
    
    def __init__(self):
        self.detector = UniversalBookDetector()
    
    def create_adaptive_config(self, characteristics: BookCharacteristics) -> AdaptiveConfig:
        """Create processing configuration adapted to book characteristics"""
        
        config = AdaptiveConfig()
        
        # Adapt based on book type
        if characteristics.book_type in ['physics', 'mathematics']:
            config.preserve_equations = True
            config.equation_cleanup_mode = 'preserve'
            config.equation_aware_capitalization = True
            config.preserve_mathematical_notation = True
            config.adjusted_redundancy_threshold = 0.6  # More lenient for equations
            config.chunk_by_equations = True
            
        elif characteristics.book_type == 'programming':
            config.preserve_code_blocks = True
            config.preserve_equations = False
            config.equation_cleanup_mode = 'remove'
            config.technical_term_preservation = True
            config.adjusted_redundancy_threshold = 0.75
            
        elif characteristics.book_type == 'literature':
            config.preserve_equations = False
            config.preserve_code_blocks = False
            config.equation_cleanup_mode = 'remove'
            config.adjusted_coherence_threshold = 0.4  # Higher expectation for literature
            config.technical_term_preservation = False
            
        elif characteristics.book_type == 'mixed':
            # Balanced approach for mixed content
            config.preserve_equations = characteristics.equation_ratio > 0.1
            config.preserve_code_blocks = characteristics.code_ratio > 0.1
            config.technical_term_preservation = characteristics.technical_term_density > 0.05
            config.adjusted_redundancy_threshold = 0.7
            
        # Adapt to text quality
        if characteristics.estimated_ocr_quality < 0.7:
            config.adjusted_coherence_threshold *= 0.8  # More lenient for poor OCR
            
        # Adapt to symbol density
        if characteristics.symbol_density > 0.3:
            config.preserve_mathematical_notation = True
            config.adjusted_redundancy_threshold *= 0.9
        
        # Adapt chunking strategy
        if characteristics.equation_ratio > 0.15:
            config.adaptive_chunk_size = True
            config.respect_figure_boundaries = True
        
        return config
    
    def get_evaluation_adjustments(self, characteristics: BookCharacteristics) -> Dict[str, Any]:
        """Get evaluation configuration adjustments based on book characteristics"""
        
        adjustments = {}
        
        # Adjust evaluation weights based on book type
        if characteristics.book_type in ['physics', 'mathematics']:
            adjustments.update({
                'grammaticality_weight': 0.1,  # Lower weight, equations break grammar rules
                'non_redundancy_weight': 0.25,  # Lower weight, equations naturally repeat
                'coherency_weight': 0.2,  # Lower weight, technical content less narrative
                'topic_consistency_weight': 0.45,  # Higher weight, domain consistency important
                'capitalization_weight': 0.3,  # Lower weight, equations have different rules
            })
            
        elif characteristics.book_type == 'programming':
            adjustments.update({
                'grammaticality_weight': 0.12,  # Code breaks grammar
                'non_redundancy_weight': 0.3,  # Code examples may repeat patterns
                'coherency_weight': 0.25,
                'topic_consistency_weight': 0.33,
            })
            
        elif characteristics.book_type == 'literature':
            adjustments.update({
                'grammaticality_weight': 0.2,  # Higher weight for literature
                'non_redundancy_weight': 0.35,
                'coherency_weight': 0.3,  # Higher weight for narrative flow
                'topic_consistency_weight': 0.15,  # Lower weight, topics can vary
            })
        
        # Adjust thresholds based on text quality
        if characteristics.estimated_ocr_quality < 0.8:
            adjustments['ocr_quality_penalty'] = 1.0 - characteristics.estimated_ocr_quality
        
        return adjustments
    
    def get_processing_recommendations(self, characteristics: BookCharacteristics) -> Dict[str, Any]:
        """Get processing recommendations based on book characteristics"""
        
        recommendations = {
            'detected_type': characteristics.book_type,
            'confidence': characteristics.confidence,
            'recommended_approach': 'standard'
        }
        
        # Specific recommendations based on type
        if characteristics.book_type in ['physics', 'mathematics']:
            recommendations.update({
                'recommended_approach': 'equation_preserving',
                'special_handling': [
                    'preserve_mathematical_notation',
                    'equation_aware_chunking',
                    'relaxed_grammar_evaluation'
                ],
                'chunk_size_modifier': 1.2,  # Larger chunks for equation context
            })
            
        elif characteristics.book_type == 'programming':
            recommendations.update({
                'recommended_approach': 'code_preserving',
                'special_handling': [
                    'preserve_code_blocks',
                    'technical_term_preservation',
                    'code_aware_evaluation'
                ],
                'chunk_size_modifier': 0.9,  # Smaller chunks for code examples
            })
            
        elif characteristics.equation_ratio > 0.3 or characteristics.symbol_density > 0.4:
            recommendations.update({
                'recommended_approach': 'high_technical_content',
                'special_handling': [
                    'symbol_preservation',
                    'technical_content_chunking',
                    'adjusted_evaluation_thresholds'
                ]
            })
        
        return recommendations


# Usage example and integration point
def analyze_book_automatically(chunks: List[Dict]) -> Tuple[BookCharacteristics, AdaptiveConfig, Dict[str, Any]]:
    """Main function to analyze a book and return adaptive configurations"""
    
    processor = AdaptiveBookProcessor()
    
    # Detect book characteristics
    characteristics = processor.detector.detect_book_characteristics(chunks)
    
    # Create adaptive configuration
    adaptive_config = processor.create_adaptive_config(characteristics)
    
    # Get evaluation adjustments
    eval_adjustments = processor.get_evaluation_adjustments(characteristics)
    
    # Get processing recommendations
    recommendations = processor.get_processing_recommendations(characteristics)
    
    return characteristics, adaptive_config, {
        'evaluation_adjustments': eval_adjustments,
        'processing_recommendations': recommendations
    }


if __name__ == "__main__":
    # Example usage
    print("🔍 Adaptive Book Analyzer - Universal Detection System")
    print("Automatically detects and adapts to any book type!")
    
    
    physics_sample = """
    Chapter 1: Classical Mechanics
    
    The equation of motion is given by F = ma, where F is force, m is mass, and a is acceleration.
    
    For a particle in a potential field V(x), the total energy E is:
    E = ½mv² + V(x)
    
    The Schrödinger equation in quantum mechanics is:
    iℏ ∂ψ/∂t = Ĥψ
    
    Figure 1.1 shows the potential energy diagram.
    """
    
    # This would normally be called with actual chunks from your PDF processor
    test_chunks = [{'text': physics_sample}]
    
    characteristics, config, adjustments = analyze_book_automatically(test_chunks)
    
    print(f"\n📖 Detected book type: {characteristics.book_type}")
    print(f"🎯 Confidence: {characteristics.confidence:.2f}")
    print(f"📊 Content ratios - Equations: {characteristics.equation_ratio:.2f}, Code: {characteristics.code_ratio:.2f}")
    print(f"⚙️  Recommended approach: {adjustments['processing_recommendations']['recommended_approach']}")