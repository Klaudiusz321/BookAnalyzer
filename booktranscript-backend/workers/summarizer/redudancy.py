from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict
import numpy as np
from evaluations.intrinsic.cosine_sim import CosineSimilarity, CosineConfig

@dataclass(slots=True)
class MMRConfig:
    alpha: float = 0.7
    beta: float = 0.2
    gamma: float = 0.1
    per_doc_cap: int = 200

class MMRSelector:
    
    def __init__(self, cfg: MMRConfig | None = None, assume_normalized: bool = True) -> None:
        self.cfg = cfg or MMRConfig()
        self.cos = CosineSimilarity(CosineConfig(assume_normalized=assume_normalized))
    
    def select(
        self,
        sent_vecs: np.ndarray,
        rel: np.ndarray,
        sal: np.ndarray,
        k: int,
        doc_ids: List[int] | None = None) -> List[int]:
        
        n = int(sent_vecs.shape[0])
        if n == 0 or k <= 0:
            return []
        
        doc_ids = doc_ids or [0] * n

        r = rel.copy()
        s = sal.copy()
        if r.max() > 0: r /= r.max()
        if s.max() > 0: s /= s.max()

        selected: List[int] = []
        used_per_docs: Dict[int, int] = {}
        candidates = set(range(n))

        while len(selected) < min(k, n) and candidates:
            best_id, best_score = None, -1e9
            for i in list(candidates):
                if self.cfg.per_doc_cap and used_per_docs.get(doc_ids[i], 0) >= self.cfg.per_doc_cap:
                    continue
                
                # Oblicz similarity matrix dla current sentence z już wybranymi
                if selected:
                    sim_matrix = self.cos.sim_matrix(sent_vecs[[i] + selected])
                    red = float(sim_matrix[0, 1:].max())
                else:
                    red = 0.0
                    
                score = self.cfg.alpha * r[i] + self.cfg.beta * s[i] - self.cfg.gamma * red
                if score > best_score:
                    best_id, best_score = i, score
            if best_id is None:
                break
            selected.append(best_id)
            candidates.remove(best_id)
            used_per_docs[doc_ids[best_id]] = used_per_docs.get(doc_ids[best_id], 0) + 1

        return selected
