from __future__ import annotations
from typing import List, Dict, Any, Tuple
import numpy as np
import re
from collections import Counter

def preprocess_text(text: str) -> str:
    """Clean and preprocess text for evaluation."""
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text.strip())
    
    # Remove HTML tags if any
    text = re.sub(r'<[^>]+>', '', text)
    
    # Normalize punctuation
    text = re.sub(r'([.!?])\1+', r'\1', text)  # Remove repeated punctuation
    
    return text

def split_into_sentences(text: str) -> List[str]:
    """Split text into sentences."""
    # Simple sentence splitting
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    return sentences

def calculate_compression_ratio(original_text: str, summary: str) -> float:
    """Calculate compression ratio (summary length / original length)."""
    if not original_text:
        return 0.0
    return len(summary.split()) / len(original_text.split())

def calculate_reduction_percentage(original_text: str, summary: str) -> float:
    """Calculate percentage reduction in text length."""
    original_words = len(original_text.split())
    summary_words = len(summary.split())
    
    if original_words == 0:
        return 0.0
        
    reduction = (original_words - summary_words) / original_words
    return reduction * 100

def extract_key_phrases(text: str, top_k: int = 10) -> List[str]:
    """Extract key phrases from text using simple n-gram frequency."""
    words = text.lower().split()
    
    # Extract bigrams and trigrams
    phrases = []
    
    # Bigrams
    for i in range(len(words) - 1):
        phrase = f"{words[i]} {words[i+1]}"
        phrases.append(phrase)
    
    # Trigrams
    for i in range(len(words) - 2):
        phrase = f"{words[i]} {words[i+1]} {words[i+2]}"
        phrases.append(phrase)
    
    # Count frequencies
    phrase_counts = Counter(phrases)
    
    # Return top phrases
    return [phrase for phrase, count in phrase_counts.most_common(top_k)]

def calculate_lexical_diversity(text: str) -> float:
    """Calculate lexical diversity (unique words / total words)."""
    words = text.lower().split()
    if not words:
        return 0.0
    
    unique_words = len(set(words))
    total_words = len(words)
    
    return unique_words / total_words

def calculate_readability_score(text: str) -> Dict[str, float]:
    """Calculate basic readability metrics."""
    sentences = split_into_sentences(text)
    words = text.split()
    
    if not sentences or not words:
        return {
            'avg_sentence_length': 0.0,
            'avg_word_length': 0.0,
            'sentence_count': 0,
            'word_count': 0
        }
    
    # Average sentence length
    avg_sentence_length = len(words) / len(sentences)
    
    # Average word length
    avg_word_length = sum(len(word) for word in words) / len(words)
    
    return {
        'avg_sentence_length': avg_sentence_length,
        'avg_word_length': avg_word_length,
        'sentence_count': len(sentences),
        'word_count': len(words)
    }

def normalize_scores(scores: List[float]) -> List[float]:
    """Normalize scores to 0-1 range."""
    if not scores:
        return []
    
    min_score = min(scores)
    max_score = max(scores)
    
    if min_score == max_score:
        return [1.0] * len(scores)
    
    return [(score - min_score) / (max_score - min_score) for score in scores]

def weighted_average(values: List[float], weights: List[float]) -> float:
    """Calculate weighted average."""
    if len(values) != len(weights):
        raise ValueError("Values and weights must have the same length")
    
    if not values:
        return 0.0
    
    if sum(weights) == 0:
        return sum(values) / len(values)
    
    return sum(v * w for v, w in zip(values, weights)) / sum(weights)

def confidence_interval(scores: List[float], confidence: float = 0.95) -> Tuple[float, float]:
    """Calculate confidence interval for scores."""
    if len(scores) < 2:
        return (0.0, 0.0)
    
    mean_score = np.mean(scores)
    std_score = np.std(scores, ddof=1)
    
    # Simple approximation using normal distribution
    z_score = 1.96 if confidence == 0.95 else 2.58  # for 95% or 99%
    margin = z_score * (std_score / np.sqrt(len(scores)))
    
    return (mean_score - margin, mean_score + margin)

def statistical_significance(scores1: List[float], scores2: List[float]) -> Dict[str, Any]:
    """Basic statistical comparison between two sets of scores."""
    if len(scores1) < 2 or len(scores2) < 2:
        return {'significant': False, 'reason': 'Insufficient data'}
    
    mean1, mean2 = np.mean(scores1), np.mean(scores2)
    std1, std2 = np.std(scores1, ddof=1), np.std(scores2, ddof=1)
    
    # Simple t-test approximation
    pooled_std = np.sqrt(((len(scores1) - 1) * std1**2 + (len(scores2) - 1) * std2**2) / 
                        (len(scores1) + len(scores2) - 2))
    
    if pooled_std == 0:
        return {'significant': False, 'reason': 'No variance'}
    
    t_stat = (mean1 - mean2) / (pooled_std * np.sqrt(1/len(scores1) + 1/len(scores2)))
    
    # Rough significance threshold (t > 2.0 for p < 0.05)
    significant = abs(t_stat) > 2.0
    
    return {
        'significant': significant,
        't_statistic': t_stat,
        'mean_difference': mean1 - mean2,
        'effect_size': (mean1 - mean2) / pooled_std if pooled_std > 0 else 0.0
    }

def rank_summaries(summaries: List[str], scores: List[float]) -> List[Tuple[int, str, float]]:
    """Rank summaries by their scores."""
    if len(summaries) != len(scores):
        raise ValueError("Number of summaries must match number of scores")
    
    # Create list of (index, summary, score) tuples
    summary_scores = [(i, summary, score) for i, (summary, score) in enumerate(zip(summaries, scores))]
    
    # Sort by score (descending)
    ranked = sorted(summary_scores, key=lambda x: x[2], reverse=True)
    
    return ranked

def format_evaluation_report(evaluation_results: Dict[str, Any]) -> str:
    """Format evaluation results into a readable report."""
    report = ["=== EVALUATION REPORT ===\n"]
    
    # Basic metrics
    if 'summary_length' in evaluation_results:
        report.append(f"Summary Length: {evaluation_results['summary_length']} words")
    
    if 'summary_char_count' in evaluation_results:
        report.append(f"Character Count: {evaluation_results['summary_char_count']}")
    
    # Overall score
    if 'overall_score' in evaluation_results:
        report.append(f"Overall Score: {evaluation_results['overall_score']:.3f}")
    
    report.append("")
    
    # Intrinsic metrics
    if 'intrinsic' in evaluation_results:
        report.append("--- INTRINSIC METRICS ---")
        intrinsic = evaluation_results['intrinsic']
        
        if 'coherency' in intrinsic:
            coh = intrinsic['coherency']
            report.append(f"Coherency Score: {coh.get('overall_coherence', 0):.3f}")
        
        if 'grammaticality' in intrinsic:
            gram = intrinsic['grammaticality']
            report.append(f"Grammaticality Score: {gram.get('overall_grammaticality', 0):.3f}")
        
        if 'non_redundancy' in intrinsic:
            nr = intrinsic['non_redundancy']
            report.append(f"Non-Redundancy Score: {nr.get('non_redundancy_score', 0):.3f}")
        
        if 'topic_consistency' in intrinsic:
            report.append(f"Topic Consistency: {intrinsic['topic_consistency']:.3f}")
        
        report.append("")
    
    # Reference-based metrics
    if 'reference_based' in evaluation_results:
        report.append("--- REFERENCE-BASED METRICS ---")
        ref_based = evaluation_results['reference_based']
        
        if 'rouge' in ref_based:
            rouge = ref_based['rouge']
            if 'rouge_1' in rouge:
                r1 = rouge['rouge_1']
                report.append(f"ROUGE-1 F1: {r1.get('f_score', 0):.3f}")
            if 'rouge_2' in rouge:
                r2 = rouge['rouge_2']
                report.append(f"ROUGE-2 F1: {r2.get('f_score', 0):.3f}")
            if 'rouge_l' in rouge:
                rl = rouge['rouge_l']
                report.append(f"ROUGE-L F1: {rl.get('f_score', 0):.3f}")
        
        if 'semantic_similarity' in ref_based:
            report.append(f"Semantic Similarity: {ref_based['semantic_similarity']:.3f}")
    
    return "\n".join(report)
