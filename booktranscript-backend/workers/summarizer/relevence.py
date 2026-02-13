from __future__ import annotations
from dataclasses import dataclass
import numpy as np

@dataclass
class QueryRelevanceConfig:
    assume_normalized: bool = True   # jeśli embedy robisz z normalize=True
    rescale: str = "shift"           # "none" | "clip" | "shift" | "softmax"
    temperature: float = 0.07        # dla softmax
    normalize_output: bool = False   # czy sumarycznie znormalizować do 1
    eps: float = 1e-9

class QueryRelevance:
    def __init__(self, cfg: QueryRelevanceConfig | None = None):
        self.cfg = cfg or QueryRelevanceConfig()

    def scores(self, query_vec: np.ndarray | None, sent_vecs: np.ndarray) -> np.ndarray:
        n = int(sent_vecs.shape[0]) if sent_vecs is not None else 0
        if n == 0:
            return np.zeros((0,), dtype=np.float32)

        # brak zapytania → wszyscy równi
        if query_vec is None:
            out = np.full(n, 1.0 / n, dtype=np.float32)
            return out

        q = query_vec.astype(np.float32, copy=False)
        S = sent_vecs.astype(np.float32, copy=False)

        # kosinus
        if self.cfg.assume_normalized:
            sim = S @ q
        else:
            qn = np.linalg.norm(q) + self.cfg.eps
            sn = np.linalg.norm(S, axis=1) + self.cfg.eps
            sim = (S @ q) / (sn * qn)

        # przeskalowanie
        mode = self.cfg.rescale
        if mode == "clip":
            sim = np.clip(sim, 0.0, 1.0)
        elif mode == "shift":
            # zachowuje kolejność także dla wartości <0
            sim = 0.5 * (sim + 1.0)   # w [0,1]
        elif mode == "softmax":
            t = max(self.cfg.temperature, self.cfg.eps)
            x = sim / t
            x = x - x.max()           # stabilizacja
            sim = np.exp(x)
            sim = sim / (sim.sum() + self.cfg.eps)
        # else: "none" → surowy kosinus

        # opcjonalna normalizacja do rozkładu
        if self.cfg.normalize_output and mode != "softmax":
            sim = sim / (sim.sum() + self.cfg.eps)

        return sim.astype(np.float32)
