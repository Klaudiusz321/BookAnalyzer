from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional
import numpy as np

from .hybrid import HybridConfig, HybridSummarizer
from .redudancy import MMRConfig

@dataclass(slots=True)
class RouterConfig:
    max_sentences: int = 100
    per_doc_cap_ratio: float = 0.4

class SummaryRouter:
    
    def __init__(self, cfg: RouterConfig | None = None) -> None:
        self.cfg = cfg or RouterConfig()

    def select(self, sent_vecs, rel, sal, k, doc_ids=None):
        
        hyb_cfg = HybridConfig(max_sentences=k, mmr=None)  
        summarizer = HybridSummarizer(hyb_cfg)
        return summarizer.select(sent_vecs, rel, sal, k, doc_ids)

    def summarize(self,
              sentences: List[str],
              sent_vecs: np.ndarray,
              doc_ids: Optional[List[int]] = None,
              query_vec: Optional[np.ndarray] = None,
              ) -> List[str]:
        n = len(sentences)
        if n == 0:
            return []

        per_doc_cap = max(1, int(np.ceil(self.cfg.per_doc_cap_ratio * self.cfg.max_sentences)))

        if query_vec is None:
            mmr_cfg = MMRConfig(alpha=0.0, beta=1.0, gamma=0.35, per_doc_cap=per_doc_cap)
        else:
            mmr_cfg = MMRConfig(alpha=0.55, beta=0.45, gamma=0.40, per_doc_cap=per_doc_cap)
        
        hyb_cfg = HybridConfig(max_sentences=self.cfg.max_sentences, mmr=mmr_cfg)
        summarizer = HybridSummarizer(hyb_cfg)

        return summarizer.summarize(
            sentences=sentences,
            sent_vecs=sent_vecs,
            query_vec=query_vec,
            doc_ids=doc_ids if doc_ids is not None else [0]*n,
        )