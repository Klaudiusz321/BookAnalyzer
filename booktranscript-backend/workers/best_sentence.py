# workers/page_reducer.py
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional, Tuple, Dict
import math
import re
import numpy as np

from workers.cleaner import TextCleaner
from workers.vectorize import TextVectorizer, VectorizeConfig
from workers.summarizer.router import SummaryRouter
from workers.identify import DocumentStructureIdentifier


@dataclass
class BestSentenceConfig:
    # shortlist i zwracane top-k
    shortlist_k: int = 12
    return_k: int = 2              # ile zdań zwracać z jednej strony (1 = „best sentence”)
    use_mmr: bool = True
    mmr_diversity: float = 0.45    # λ w MMR (0..1), większe → większa dywersyfikacja

    # wagi główne (sumarycznie możesz normalizować, ale nie trzeba)
    w_sem: float = 0.70            # semantyka: cos(V_i, qv/centroid)
    w_idf: float = 0.30            # informacyjność: sum idf / sqrt(len)

    # dodatki (opcjonalne; ustaw 0.0, by wyłączyć)
    w_keywords: float = 0.05       # boost za słowa-klucze (exact/substring)
    w_numeric: float = 0.05        # bonus za pary (liczba + jednostka)
    w_position: float = 0.03       # delikatny bonus dla wcześniejszych zdań
    w_length: float = 0.02         # szeroki „kapelusz” długości

    # długość – szeroki sweet-spot
    length_mu: float = 120.0
    length_sigma: float = 90.0

    # noise (włącz/wyłącz)
    hard_filter_noise: bool = True


class BestSentence:
    """
    Minimalistyczny, przewidywalny reduktor:
      score = w_sem * semantic + w_idf * informativeness
              + w_keywords * kw + w_numeric * num + w_position * pos + w_length * len
    Brak kar „z czapy”. MMR opcjonalny i TYLKO na krótkiej shortliście.
    """

    _RE_SENT_END  = re.compile(r'[.!?]["\')]?$')
    _RE_TOKEN     = re.compile(r"[a-zA-ZÀ-ÖØ-öø-ÿ0-9']{3,}")  # tokeny ≥3 znaki
    _RE_NUM_UNIT  = re.compile(r"\b\d+(?:\.\d+)?\s?(%|km|m|cm|mm|µm|nm|kg|g|mg|°c|°f|ghz|mhz|khz|hz|mb|gb|tb|fps)\b", re.I)

    _NOISE_PHRASES = tuple(s.lower() for s in (
        'table of contents', 'contents', 'index',
        'mit license', 'apache license', 'bsd license', 'gnu general public license',
        'creative commons', 'all rights reserved', 'warranty', 'liability'
    ))

    def __init__(self, vec: Optional[TextVectorizer] = None, cfg: Optional[BestSentenceConfig] = None, summary_router: Optional[SummaryRouter] = None):
        self.cfg = cfg or BestSentenceConfig()
        self.vec = vec or TextVectorizer(VectorizeConfig(mode="e5", normalize=True))
        self.cleaner = TextCleaner()
        self.identify = DocumentStructureIdentifier()
        self.summary_router = summary_router

    # --------- public API ---------

    def reduce_page(
        self,
        page_text: str,
        keywords: List[str],
        query: Optional[str] = None,
        vec: Optional[int] = None,
    ) -> Dict[str, object]:
        
        sents = self.cleaner.split_sentences(page_text)
        
        # print(f"[DEBUG] Page text: {page_text[:80]}")
        # print(f"[DEBUG] Sentences found: {len(sents)}")
        # print(f"[DEBUG] Sentences: {sents[:3]}")
        if not sents:
            return {"best": None, "topk": [], "scores": [], "shortlist": [], "shortlist_scores": []}

        types = ["code" if self.identify._is_code_like(s) else "prose" for s in sents]
        prose = [s for s,t in zip(sents, types) if t=="prose"]
        code = [s for s,t in zip(sents, types) if t=="code"]
        print(f"[REDUCE] total sents={len(sents)} | prose={len(prose)} | code={len(code)}")

        k_total = min(self.cfg.shortlist_k, len(sents))
        k_prose = max(3, int(0.7 * k_total))
        k_code  = max(3, k_total - k_prose)

        top_prose, sc_prose = self._score_pool(prose, query, keywords, k_prose, 1,
                                            0.70,0.30, 0.05,0.05,0.03,0.02, 120.0,90.0)
        top_code,  sc_code  = self._score_pool(code,  query, keywords, k_code,  max(1, self.cfg.return_k-1),
                                            0.50,0.15, 0.08,0.15,0.02,0.03, 80.0,50.0)
        best_prose = top_prose[0] if top_prose else None
        best_code  = top_code[0]  if top_code else None
        best = best_prose or best_code
        topk = (top_prose or []) + (top_code or [])
        
        print(f"[REDUCE] best_prose={bool(best_prose)} best_code={bool(best_code)} topk={len(topk)}")
        return {
        "best": best,
        "topk": topk,
        "scores": (sc_prose or []) + (sc_code or []),
        "best_prose": best_prose,
        "best_code":  best_code,
        "page_candidates_prose": top_prose or [],
        "page_candidates_code":  top_code  or [],
        }






    def _tokens(self, s: str) -> List[str]:
        return [m.group(0).lower() for m in self._RE_TOKEN.finditer(s)]

    def _idf_per_page(self, sents: List[str]) -> Dict[str, float]:
        # Prosty IDF: idf = log((1+S)/(1+df)) + 1  (S = #zdań)
        S = len(sents)
        df: Dict[str, int] = {}
        for s in sents:
            seen = set(self._tokens(s))
            for t in seen:
                df[t] = df.get(t, 0) + 1
        return {t: math.log((1 + S) / (1 + c)) + 1.0 for t, c in df.items()}

    def _informativeness(self, sents: List[str], idf: Dict[str, float]) -> np.ndarray:
        vals = []
        for s in sents:
            toks = self._tokens(s)
            if not toks:
                vals.append(0.0)
                continue
            score = sum(idf.get(t, 1.0) for t in toks) / math.sqrt(len(toks))
            vals.append(score)
        vals = np.array(vals, dtype=np.float32)
        return self._minmax(vals)

    def _emb(self, sents: List[str]) -> np.ndarray:
        embs = self.vec.vectorize_sentences(sents)
        V = np.array([e["embedding"] for e in embs], dtype=np.float32)
        # zakładamy normalize=True w VectorizeConfig; jeśli nie – odkomentować:
        # V = V / np.maximum(1e-8, np.linalg.norm(V, axis=1, keepdims=True))
        return V

    def _semantic(self, sents: List[str], query: Optional[str]) -> np.ndarray:
        V = self._emb(sents)
        if query:
            qv = self._emb([query])[0]
        else:
            qv = V.mean(axis=0)
        # cos
        return (V @ qv).astype(np.float32)

    def _base_scores(self, sents: List[str], query: Optional[str]) -> np.ndarray:
        sem = self._semantic(sents, query)
        idf = self._idf_per_page(sents)
        info = self._informativeness(sents, idf)
        return self.cfg.w_sem * sem + self.cfg.w_idf * info

    def _keywords_bonus(self, sents: List[str], keywords: List[str]) -> np.ndarray:
        kws = [k.strip().lower() for k in keywords if k and len(k.strip()) >= 3][:80]
        if not kws:
            return np.zeros(len(sents), dtype=np.float32)
        out = []
        for s in sents:
            low = s.lower()
            cnt = sum(1 for k in kws if k in low)
            out.append(min(1.0, 0.2 + 0.04 * cnt))  # skala 0.0..1.0 (miękko)
        return np.array(out, dtype=np.float32)

    def _numeric_bonus(self, sents: List[str]) -> np.ndarray:
        out = []
        for s in sents:
            m = len(self._RE_NUM_UNIT.findall(s))
            if m == 0:
                out.append(0.0)
            elif m <= 3:
                out.append(0.33 * m)   # do ~1.0
            else:
                out.append(1.0)
        return np.array(out, dtype=np.float32)

    def _position_bonus(self, n: int) -> np.ndarray:
        if n <= 1:
            return np.zeros(1, dtype=np.float32)
        # lekki spadek liniowy – bez „wpychania” boilerplate’u
        return np.linspace(1.0, 0.2, num=n, dtype=np.float32)

    def _length_bonus(self, sents: List[str], mu: float, sigma: float) -> np.ndarray:
        L = np.array([len(s) for s in sents], dtype=np.float32)
        val = np.exp(-((L - mu) ** 2) / (2.0 * (sigma ** 2)))
        return val  # 0..1

    @staticmethod
    def _minmax(x: np.ndarray) -> np.ndarray:
        if x.size == 0:
            return x
        mn, mx = float(x.min()), float(x.max())
        if mx - mn < 1e-8:
            return np.zeros_like(x, dtype=np.float32)
        return ((x - mn) / (mx - mn)).astype(np.float32)

    def _score_pool(self, pool, query, keywords,
                     k_short, return_k, w_sem, w_idf, 
                     w_kw, w_num, w_pos, w_len,
                    mu, sigma):
        if not pool:
            return [], []

        old_sem, old_idf = self.cfg.w_sem, self.cfg.w_idf
        self.cfg.w_sem, self.cfg.w_idf = w_sem, w_idf

        base = self._base_scores(pool, query)
        add = np.zeros(len(pool), dtype=np.float32)
        if w_kw  > 0.0 and keywords: add += w_kw  * self._keywords_bonus(pool, keywords)
        if w_num > 0.0:              add += w_num * self._numeric_bonus(pool)
        if w_pos > 0.0:              add += w_pos * self._position_bonus(len(pool))
        if w_len > 0.0:              add += w_len * self._length_bonus(pool, mu, sigma)

        scores = base + add
        order = np.argsort(scores)[::-1][:min(k_short, len(pool))]
        top   = [pool[i] for i in order[:return_k]]
        top_s = self._minmax(np.array([scores[i] for i in order[:return_k]], dtype=np.float32)).tolist()

        self.cfg.w_sem, self.cfg.w_idf = old_sem, old_idf
        return top, top_s

    