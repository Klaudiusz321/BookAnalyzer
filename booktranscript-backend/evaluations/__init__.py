"""
Unified evaluations module - all evaluation tools in one place.
"""

# Intrinsic evaluations
# from .intrinsic.coherancy import CoherencyEvaluator, CoherencyConfig  # TYMCZASOWO WYŁĄCZONE - błędna nazwa pliku
from .intrinsic.grammaticality import GrammaticalityEvaluator
from .intrinsic.non_redudancy import NonRedundancyEvaluator
from .intrinsic.rouge import RougeEvaluator, RougeConfig
from .intrinsic.cosine_sim import CosineSimilarity, CosineConfig

# Quick evaluation function
def evaluate_summary(summary_text: str, keywords: list = None):
    """
    Quick all-in-one evaluation function.
    
    Args:
        summary_text: Text to evaluate
        keywords: Optional keywords for coverage calculation
        
    Returns:
        Dict with all evaluation scores
    """
    results = {}
    
    # Coherency - TYMCZASOWO WYŁĄCZONE
    # coherency_eval = CoherencyEvaluator(CoherencyConfig())
    # coherency_score = coherency_eval.evaluate(summary_text)
    # results["coherency"] = coherency_score.overall_coherence
    results["coherency"] = 0.5  # Placeholder
    
    # Grammaticality
    grammar_eval = GrammaticalityEvaluator()
    grammar_score = grammar_eval.evaluate(summary_text)
    results["grammaticality"] = grammar_score.overall_grammaticality
    
    # Non-redundancy
    redundancy_eval = NonRedundancyEvaluator()
    redundancy_score = redundancy_eval.evaluate(summary_text)
    results["non_redundancy"] = redundancy_score.non_redundancy_score
    
    # Overall score
    results["overall_score"] = (
        results["coherency"] + 
        results["grammaticality"] + 
        results["non_redundancy"]
    ) / 3
    
    # Keyword coverage if provided
    if keywords:
        summary_lower = summary_text.lower()
        keyword_hits = sum(1 for kw in keywords if kw.lower() in summary_lower)
        results["keyword_coverage"] = keyword_hits / max(len(keywords), 1)
    
    return results

# Export all
__all__ = [
    'CoherencyEvaluator', 'CoherencyConfig',
    'GrammaticalityEvaluator', 
    'NonRedundancyEvaluator',
    'RougeEvaluator', 'RougeConfig',
    'CosineSimilarity', 'CosineConfig',
    'evaluate_summary'
]
