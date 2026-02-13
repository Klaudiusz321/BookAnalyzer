from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional
import numpy as np

from evaluations.intrinsic.cosine_sim import CosineConfig, CosineSimilarity
from .textrank import TextRank, TextRankConfig
from .relevence import QueryRelevance, QueryRelevanceConfig
from .redudancy import MMRSelector, MMRConfig

@dataclass(slots=True)
class HybridConfig:
    max_sentences: int = 10
    textrank: TextRankConfig = None
    mmr: MMRConfig = None
    qrel: QueryRelevanceConfig = None
    assume_normalized: bool = True
    
    def __post_init__(self):
        if self.textrank is None:
            self.textrank = TextRankConfig()
        if self.mmr is None:
            self.mmr = MMRConfig()

class HybridSummarizer:

    def __init__(self, cfg: HybridConfig | None = None) -> None:
        self.cfg = cfg or HybridConfig()
        self.textrank = TextRank(self.cfg.textrank)
        self.rel = QueryRelevance(self.cfg.qrel or QueryRelevanceConfig())
        self.mmr = MMRSelector(self.cfg.mmr, assume_normalized=self.cfg.assume_normalized)
        self.cos = CosineSimilarity(CosineConfig(assume_normalized=self.cfg.assume_normalized))
        
    
    def select(self, sent_vecs, rel, sal, k, doc_ids=None):
        return self.mmr.select(sent_vecs, rel, sal, k, doc_ids)


    def summarize(self,
                  sentences: List[str],
                  sent_vecs: np.ndarray,
                  query_vec: Optional[np.ndarray] = None,
                  doc_ids: Optional[List[int]] = None) -> List[str]:
        n = len(sentences)
        if n == 0:
            return []
        
        sim_mat = self.cos.sim_matrix(sent_vecs)
        sal = self.textrank.scores(sim_mat)

        rel = self.rel.scores(query_vec, sent_vecs)

        chosen = self.mmr.select(
            sent_vecs=sent_vecs,
            rel=rel,
            sal=sal,
            k=self.cfg.max_sentences,
            doc_ids=doc_ids or [0]*n
        )
        chosen_sorted = sorted(chosen)
        return [sentences[i] for i in chosen_sorted]
