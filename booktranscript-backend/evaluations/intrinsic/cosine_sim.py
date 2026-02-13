from __future__ import annotations
from dataclasses import dataclass
from typing import Tuple, List
import numpy as np

@dataclass(slots=True)
class CosineConfig:
    eps: float = 1e-9
    default_topk: int = 10
    default_threshold: float = 0.0
    symmetric_graph: bool = True
    assume_normalized: bool = False 

class CosineSimilarity:

    def __init__(self, cfg: CosineConfig | None = None) -> None:
        self.cfg = cfg or CosineConfig()

    def normalize_l2(self, X: np.ndarray, copy: bool = True) -> np.ndarray:
        if copy:
            X = X.copy()
        norms = np.linalg.norm(X, axis=1, keepdims=True) + self.cfg.eps
        X /= norms
        return X
    
    def sim(self, a: np.ndarray, b: np.ndarray) -> float:
        a = a.ravel(); b = b.ravel()
        denom = (np.linalg.norm(a) * np.linalg.norm(b)) + self.cfg.eps
        return float(np.dot(a,b)/denom)
    
    def sim_matrix(self, X: np.ndarray, *, already_normalized: bool | None = None) -> np.ndarray:
        if already_normalized is None:
            already_normalized = self.cfg.assume_normalized
        Xn = X if already_normalized else self.normalize_l2(X, copy=True)
        S = Xn @ Xn.T
        np.clip(S, -1.0, 1.0, out=S)
        np.fill_diagonal(S, 0.0)
        return S
    
    def cross(self, A: np.ndarray, B: np.ndarray, *, A_normalized: bool | None = None, B_normalized: bool | None = None) -> np.ndarray:
        if A_normalized is None:
            A_normalized = self.cfg.assume_normalized
        if B_normalized is None:
            B_normalized = self.cfg.assume_normalized
        An = A if A_normalized else self.normalize_l2(A, copy=True)
        Bn = B if B_normalized else self.normalize_l2(B, copy=True)
        S = An @ Bn.T
        np.clip(S, -1.0, 1.0, out=S)
        return S
    
    def deduplication(self, 
                      texts: List[str],
                      vecs: np.ndarray,
                      threshold: float = 0.8,
                      *, already_normalized: bool | None = None) -> Tuple[List[str], List[int]]:
        
        if already_normalized is None:
            already_normalized = self.cfg.assume_normalized

        n = len(texts)
        if n == 0:
            return [], []
        S = self.sim_matrix(vecs, already_normalized=already_normalized)
        kept: List[int] = []
        banned = np.zeros(n, dtype=bool)
        for i in range(n):
            if banned[i]:
                continue
            kept.append(i)
            sims = S[i]
            too_close = sims >= threshold
            too_close[i] = False
            banned |= too_close
        return [texts[i] for i in kept], kept
