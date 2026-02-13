from __future__ import annotations
import numpy as np
from dataclasses import dataclass

@dataclass(slots=True)
class TextRankConfig:
    damping: float = 0.85
    max_iter: int = 40
    tol: float = 1e-4

class TextRank:
    def __init__(self, cfg: TextRankConfig | None = None) -> None:
        self.cfg = cfg or TextRankConfig()

    def scores(self, sim_matrix: np.ndarray) -> np.ndarray:
        n = int(sim_matrix.shape[0])
        if n == 0: 
            return np.array([], dtype=float)
        
        row_sum = sim_matrix.sum(axis=1, keepdims=True)
        W = np.divide(sim_matrix, row_sum, out=np.zeros_like(sim_matrix), where=row_sum != 0)

        pr = np.ones(n, dtype=float) / n
        teleport = np.ones(n, dtype=float) / n

        for _ in range(self.cfg.max_iter):
            new_pr = self.cfg.damping*W.T.dot(pr) + (1 - self.cfg.damping) * teleport
            if np.linalg.norm(new_pr - pr, 1) < self.cfg.tol:
                pr = new_pr
                break
            pr = new_pr

        s = pr.sum()
        return (pr/s) if s > 0 else pr
