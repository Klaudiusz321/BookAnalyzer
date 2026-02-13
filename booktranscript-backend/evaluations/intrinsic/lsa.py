from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity

@dataclass(slots=True)
class LSAConfig:
    n_components: int = 100
    max_features: int = 1000
    min_df: int = 1
    max_df: float = 0.95
    random_state: int = 42

class LSAEvaluator:
    """Latent Semantic Analysis for text similarity evaluation."""
    
    def __init__(self, cfg: LSAConfig | None = None):
        self.cfg = cfg or LSAConfig()
        self.vectorizer = TfidfVectorizer(
            max_features=self.cfg.max_features,
            min_df=self.cfg.min_df,
            max_df=self.cfg.max_df,
            stop_words='english'
        )
        self.svd = TruncatedSVD(
            n_components=self.cfg.n_components,
            random_state=self.cfg.random_state
        )
        self.is_fitted = False
    
    def fit(self, documents: List[str]) -> None:
        """Fit LSA model on document collection."""
        if not documents:
            raise ValueError("Cannot fit on empty document collection")
            
        tfidf_matrix = self.vectorizer.fit_transform(documents)
        self.svd.fit(tfidf_matrix)
        self.is_fitted = True
    
    def transform(self, documents: List[str]) -> np.ndarray:
        """Transform documents to LSA space."""
        if not self.is_fitted:
            raise ValueError("Model must be fitted before transform")
            
        tfidf_matrix = self.vectorizer.transform(documents)
        return self.svd.transform(tfidf_matrix)
    
    def fit_transform(self, documents: List[str]) -> np.ndarray:
        """Fit model and transform documents."""
        self.fit(documents)
        return self.transform(documents)
    
    def similarity(self, doc1: str, doc2: str, reference_docs: List[str] | None = None) -> float:
        """Calculate semantic similarity between two documents."""
        if reference_docs is None:
            # Use the two documents as reference
            docs = [doc1, doc2]
            lsa_vectors = self.fit_transform(docs)
            return float(cosine_similarity([lsa_vectors[0]], [lsa_vectors[1]])[0, 0])
        else:
            # Use reference documents to build semantic space
            if not self.is_fitted:
                self.fit(reference_docs)
            
            vectors = self.transform([doc1, doc2])
            return float(cosine_similarity([vectors[0]], [vectors[1]])[0, 0])
    
    def document_coherence(self, document: str, window_size: int = 3) -> float:
        """Calculate document coherence using LSA."""
        sentences = document.split('.')
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if len(sentences) < 2:
            return 1.0
            
        # Create sliding windows
        windows = []
        for i in range(len(sentences) - window_size + 1):
            window = ' '.join(sentences[i:i + window_size])
            windows.append(window)
            
        if len(windows) < 2:
            return 1.0
            
        try:
            lsa_vectors = self.fit_transform(windows)
            similarities = []
            
            for i in range(len(lsa_vectors) - 1):
                sim = cosine_similarity([lsa_vectors[i]], [lsa_vectors[i + 1]])[0, 0]
                similarities.append(sim)
                
            return float(np.mean(similarities))
        except:
            return 0.0
    
    def topic_consistency(self, summary: str, source_documents: List[str]) -> float:
        """
        Evaluate topic consistency between summary and source documents.
        IMPROVED: Better handling of length differences and topic extraction.
        """
        if not source_documents:
            return 0.0
        
        # IMPROVEMENT 1: Limit source document length to avoid dimensionality issues
        max_doc_length = 2000  # chars per document
        processed_sources = []
        for doc in source_documents:
            if len(doc) > max_doc_length:
                # Take first and last parts to maintain context
                doc = doc[:max_doc_length//2] + " " + doc[-max_doc_length//2:]
            processed_sources.append(doc)
        
        # IMPROVEMENT 2: Ensure summary has reasonable length for comparison
        if len(summary) < 100:  # Too short
            return 0.0
            
        all_docs = processed_sources + [summary]
        
        try:
            # IMPROVEMENT 3: Use more robust LSA transformation
            lsa_vectors = self.fit_transform(all_docs)
            
            if lsa_vectors.shape[0] != len(all_docs):
                return 0.0
                
            summary_vector = lsa_vectors[-1]
            source_vectors = lsa_vectors[:-1]
            
            # IMPROVEMENT 4: Calculate weighted similarity (closer docs get higher weight)
            similarities = []
            weights = []
            
            for i, source_vec in enumerate(source_vectors):
                # Calculate cosine similarity
                sim = cosine_similarity([summary_vector], [source_vec])[0, 0]
                
                # Weight by document importance (first docs are more important)
                weight = 1.0 / (1.0 + i * 0.1)  # Decreasing weight
                
                similarities.append(sim * weight)
                weights.append(weight)
                
            # IMPROVEMENT 5: Weighted average instead of simple mean
            if sum(weights) > 0:
                weighted_similarity = sum(similarities) / sum(weights)
            else:
                weighted_similarity = 0.0
            
            # IMPROVEMENT 6: Apply sigmoid to normalize extreme values
            # Transform to range [0, 1] with more reasonable distribution
            normalized_score = 2.0 / (1.0 + np.exp(-5.0 * weighted_similarity)) - 1.0
            
            return max(0.0, min(1.0, float(normalized_score)))
            
        except Exception as e:
            # Better error handling
            print(f"LSA topic_consistency error: {e}")
            return 0.0
    
    def get_topic_words(self, n_words: int = 10) -> List[List[str]]:
        """Get top words for each topic/component."""
        if not self.is_fitted:
            raise ValueError("Model must be fitted first")
            
        feature_names = self.vectorizer.get_feature_names_out()
        topics = []
        
        for topic_idx in range(self.cfg.n_components):
            top_indices = np.argsort(self.svd.components_[topic_idx])[::-1][:n_words]
            top_words = [feature_names[i] for i in top_indices]
            topics.append(top_words)
            
        return topics
