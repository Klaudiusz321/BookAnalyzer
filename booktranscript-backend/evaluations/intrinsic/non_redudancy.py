from __future__ import annotations
from dataclasses import dataclass
from typing import List, Set, Dict
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

@dataclass(slots=True)
class NonRedundancyConfig:
    similarity_threshold: float = 0.7
    ngram_range: tuple = (1, 2)
    max_features: int = 1000
    min_df: int = 1
    ngram_sizes: list = None 
    min_sentence_length: int = 0

class NonRedundancyEvaluator:
    """Evaluates text non-redundancy using multiple approaches."""
    
    def __init__(self, cfg: NonRedundancyConfig | None = None):
        self.cfg = cfg or NonRedundancyConfig()
    
    def lexical_redundancy(self, text: str) -> float:
        """Calculate lexical redundancy based on word repetition."""
        words = text.lower().split()
        if len(words) <= 1:
            return 0.0
            
        unique_words = set(words)
        redundancy = 1.0 - (len(unique_words) / len(words))
        return redundancy
    
    def sentence_redundancy(self, sentences: List[str]) -> float:
        """Calculate semantic redundancy between sentences."""
        if len(sentences) <= 1:
            return 0.0
            
        # Filter empty sentences
        sentences = [s.strip() for s in sentences if s.strip()]
        if len(sentences) <= 1:
            return 0.0
            
        try:
            vectorizer = TfidfVectorizer(
                ngram_range=self.cfg.ngram_range,
                max_features=self.cfg.max_features,
                min_df=self.cfg.min_df,
                stop_words='english'
            )
            
            tfidf_matrix = vectorizer.fit_transform(sentences)
            similarity_matrix = cosine_similarity(tfidf_matrix)
            
            # Get upper triangle (avoid diagonal and duplicates)
            redundant_pairs = 0
            total_pairs = 0
            
            for i in range(len(sentences)):
                for j in range(i + 1, len(sentences)):
                    total_pairs += 1
                    if similarity_matrix[i, j] >= self.cfg.similarity_threshold:
                        redundant_pairs += 1
            
            return redundant_pairs / total_pairs if total_pairs > 0 else 0.0
            
        except:
            return 0.0
    
    def ngram_redundancy(self, text: str, n: int = 3) -> float:
        """Calculate n-gram redundancy."""
        words = text.lower().split()
        if len(words) < n:
            return 0.0
            
        ngrams = []
        for i in range(len(words) - n + 1):
            ngram = ' '.join(words[i:i + n])
            ngrams.append(ngram)
            
        if not ngrams:
            return 0.0
            
        unique_ngrams = set(ngrams)
        redundancy = 1.0 - (len(unique_ngrams) / len(ngrams))
        return redundancy
    
    def phrase_redundancy(self, text: str) -> float:
        """Calculate redundancy at phrase level."""
        # Split by common punctuation
        phrases = []
        for delimiter in ['.', ',', ';', ':', '!', '?']:
            text = text.replace(delimiter, '|')
        
        phrases = [p.strip() for p in text.split('|') if p.strip()]
        
        if len(phrases) <= 1:
            return 0.0
            
        # Normalize phrases
        normalized_phrases = [p.lower() for p in phrases]
        unique_phrases = set(normalized_phrases)
        
        redundancy = 1.0 - (len(unique_phrases) / len(phrases))
        return redundancy
    
    def content_redundancy(self, sentences: List[str]) -> Dict[str, float]:
        text = ' '.join(sentences)
        lexical = self.lexical_redundancy(text)
        sentence = self.sentence_redundancy(sentences)
        ngram_scores = {}
        if self.cfg.ngram_sizes:
            for n in self.cfg.ngram_sizes:
                ngram_scores[f"{n}gram_redundancy"] = self.ngram_redundancy(text, n=n)
        phrase = self.phrase_redundancy(text)
        # Overall redundancy score
        overall = np.mean([lexical, sentence, *ngram_scores.values(), phrase])
        return {
            'lexical_redundancy': lexical,
            'sentence_redundancy': sentence,
            **ngram_scores,
            'phrase_redundancy': phrase,
            'overall_redundancy': overall,
            'non_redundancy_score': 1.0 - overall
        }
        
    def evaluate(self, text: str) -> Dict[str, float]:
        """Evaluate non-redundancy of text."""
        sentences = text.split('.')
        sentences = [s.strip() for s in sentences if s.strip()]
        
        return self.content_redundancy(sentences)
    
    def remove_redundant_sentences(self, sentences: List[str]) -> List[str]:
        """Remove redundant sentences from a list."""
        if len(sentences) <= 1:
            return sentences
            
        try:
            vectorizer = TfidfVectorizer(
                ngram_range=self.cfg.ngram_range,
                max_features=self.cfg.max_features,
                min_df=self.cfg.min_df,
                stop_words='english'
            )
            
            tfidf_matrix = vectorizer.fit_transform(sentences)
            similarity_matrix = cosine_similarity(tfidf_matrix)
            
            # Keep track of sentences to remove
            to_remove = set()
            
            for i in range(len(sentences)):
                if i in to_remove:
                    continue
                    
                for j in range(i + 1, len(sentences)):
                    if j in to_remove:
                        continue
                        
                    if similarity_matrix[i, j] >= self.cfg.similarity_threshold:
                        # Keep the longer sentence
                        if len(sentences[i]) >= len(sentences[j]):
                            to_remove.add(j)
                        else:
                            to_remove.add(i)
                            break
            
            return [sentences[i] for i in range(len(sentences)) if i not in to_remove]
            
        except:
            return sentences
