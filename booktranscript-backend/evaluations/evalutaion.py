from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Any
import numpy as np

# Import all evaluation modules
from .intrinsic.cosine_sim import CosineSimilarity, CosineConfig
from .intrinsic.coherancy import CoherencyEvaluator, CoherencyConfig
from .intrinsic.grammaticality import GrammaticalityEvaluator, GrammaticalityConfig
from .intrinsic.lsa import LSAEvaluator, LSAConfig
from .intrinsic.non_redudancy import NonRedundancyEvaluator, NonRedundancyConfig
from .intrinsic.rouge import RougeEvaluator, RougeConfig

@dataclass(slots=True)
class EvaluationConfig:
    """Configuration for comprehensive evaluation."""
    cosine_config: CosineConfig | None = None
    coherency_config: CoherencyConfig | None = None
    grammaticality_config: GrammaticalityConfig | None = None
    lsa_config: LSAConfig | None = None
    non_redundancy_config: NonRedundancyConfig | None = None
    rouge_config: RougeConfig | None = None
    
    # Evaluation weights
    intrinsic_weight: float = 0.6
    coherency_weight: float = 0.2
    grammaticality_weight: float = 0.1
    non_redundancy_weight: float = 0.1

class ComprehensiveEvaluator:
    """Comprehensive evaluation system for text summaries."""
    
    def __init__(self, cfg: EvaluationConfig | None = None):
        self.cfg = cfg or EvaluationConfig()
        
        # Initialize all evaluators
        self.cosine_eval = CosineSimilarity(self.cfg.cosine_config)
        self.coherency_eval = CoherencyEvaluator(self.cfg.coherency_config)
        self.grammaticality_eval = GrammaticalityEvaluator(self.cfg.grammaticality_config)
        self.lsa_eval = LSAEvaluator(self.cfg.lsa_config)
        self.non_redundancy_eval = NonRedundancyEvaluator(self.cfg.non_redundancy_config)
        self.rouge_eval = RougeEvaluator(self.cfg.rouge_config)
    
    def evaluate_summary(self, 
                        summary: str, 
                        source_documents: List[str],
                        reference_summary: str | None = None) -> Dict[str, Any]:
        """Comprehensive evaluation of a summary."""
        
        results = {
            'summary_length': len(summary.split()),
            'summary_char_count': len(summary)
        }
        
        # Intrinsic evaluations
        intrinsic_results = {}
        
        # 1. Coherency evaluation
        coherency_scores = self.coherency_eval.evaluate(summary)
        intrinsic_results['coherency'] = coherency_scores
        
        # 2. Grammaticality evaluation
        grammaticality_scores = self.grammaticality_eval.evaluate(summary)
        intrinsic_results['grammaticality'] = grammaticality_scores
        
        # 3. Non-redundancy evaluation
        non_redundancy_scores = self.non_redundancy_eval.evaluate(summary)
        intrinsic_results['non_redundancy'] = non_redundancy_scores
        
        # 4. LSA-based topic consistency
        if source_documents:
            topic_consistency = self.lsa_eval.topic_consistency(summary, source_documents)
            intrinsic_results['topic_consistency'] = topic_consistency
        
        results['intrinsic'] = intrinsic_results
        
        # Reference-based evaluations (if reference summary provided)
        if reference_summary:
            reference_results = {}
            
            # ROUGE scores
            rouge_scores = self.rouge_eval.evaluate_all(summary, reference_summary)
            reference_results['rouge'] = rouge_scores
            
            # Semantic similarity using LSA
            semantic_similarity = self.lsa_eval.similarity(summary, reference_summary, source_documents)
            reference_results['semantic_similarity'] = semantic_similarity
            
            results['reference_based'] = reference_results
        
        # Calculate overall score
        overall_score = self._calculate_overall_score(results)
        results['overall_score'] = overall_score
        
        return results
    
    def _calculate_overall_score(self, results: Dict[str, Any]) -> float:
        """Calculate weighted overall evaluation score."""
        intrinsic = results.get('intrinsic', {})
        
        # Extract key scores
        coherency_score = intrinsic.get('coherency', {}).get('overall_coherence', 0.0)
        grammaticality_score = intrinsic.get('grammaticality', {}).get('overall_grammaticality', 0.0)
        non_redundancy_score = intrinsic.get('non_redundancy', {}).get('non_redundancy_score', 0.0)
        topic_consistency = intrinsic.get('topic_consistency', 0.0)
        
        # Weighted combination
        intrinsic_score = (
            coherency_score * self.cfg.coherency_weight +
            grammaticality_score * self.cfg.grammaticality_weight +
            non_redundancy_score * self.cfg.non_redundancy_weight +
            topic_consistency * 0.3  # Topic consistency weight
        )
        
        # If reference-based scores available, include them
        reference_based = results.get('reference_based', {})
        if reference_based:
            rouge_f1 = reference_based.get('rouge', {}).get('rouge_1', {}).get('f_score', 0.0)
            semantic_sim = reference_based.get('semantic_similarity', 0.0)
            
            reference_score = (rouge_f1 + semantic_sim) / 2
            
            # Combine intrinsic and reference-based scores
            overall = (
                intrinsic_score * self.cfg.intrinsic_weight +
                reference_score * (1.0 - self.cfg.intrinsic_weight)
            )
        else:
            overall = intrinsic_score
        
        return float(np.clip(overall, 0.0, 1.0))
    
    def evaluate_multiple_summaries(self, 
                                   summaries: List[str],
                                   source_documents: List[str],
                                   reference_summaries: List[str] | None = None) -> List[Dict[str, Any]]:
        """Evaluate multiple summaries."""
        results = []
        
        for i, summary in enumerate(summaries):
            reference = reference_summaries[i] if reference_summaries and i < len(reference_summaries) else None
            
            evaluation = self.evaluate_summary(summary, source_documents, reference)
            evaluation['summary_index'] = i
            results.append(evaluation)
        
        return results
    
    def compare_summaries(self, 
                         summaries: List[str],
                         source_documents: List[str],
                         summary_names: List[str] | None = None) -> Dict[str, Any]:
        """Compare multiple summaries and rank them."""
        
        if summary_names is None:
            summary_names = [f"Summary_{i+1}" for i in range(len(summaries))]
        
        evaluations = self.evaluate_multiple_summaries(summaries, source_documents)
        
        # Rank by overall score
        ranked_summaries = sorted(
            zip(summary_names, summaries, evaluations),
            key=lambda x: x[2]['overall_score'],
            reverse=True
        )
        
        return {
            'rankings': [
                {
                    'rank': i + 1,
                    'name': name,
                    'summary': summary,
                    'evaluation': evaluation
                }
                for i, (name, summary, evaluation) in enumerate(ranked_summaries)
            ],
            'best_summary': {
                'name': ranked_summaries[0][0],
                'summary': ranked_summaries[0][1],
                'score': ranked_summaries[0][2]['overall_score']
            }
        }
