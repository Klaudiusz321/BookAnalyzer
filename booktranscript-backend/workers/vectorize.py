from __future__ import annotations
from typing import List, Dict, Optional
from dataclasses import dataclass
import os 
import numpy as np


Chunk = Dict[str, object]

@dataclass
class VectorizeConfig:
    mode:str = "tfidf"
    batch_size: int  = 256
    normalize: bool = True

class TextVectorizer:

    _shared_model = None
    _shared_mode = None

    def __init__(self, cfg: Optional[VectorizeConfig] = None):
        self.cfg = cfg or VectorizeConfig()
        self.mode = None
        if self.cfg.mode in ("sbert", "e5"):
            self._ensure_encoder()
    
    def _ensure_encoder(self):
        if TextVectorizer._shared_model is not None and TextVectorizer._shared_mode == self.cfg.mode:
            self._model = TextVectorizer._shared_model
            return
        
        from sentence_transformers import SentenceTransformer
        device="cuda" if os.environ.get("USE_CUDA", "1") == "1" and self._cuda_available() else "cpu"
        if self.cfg.mode == "e5":
            model_name = "intfloat/e5-base-v2"
        else:
            model_name = "sentence-transformers/all-mpnet-base-v2"
        self._model = SentenceTransformer(model_name, device=device)
        TextVectorizer._shared_model = self._model
        TextVectorizer._shared_mode = self.cfg.mode

    @staticmethod
    def _cuda_available() -> bool:
        try:
            import torch
            return torch.cuda.is_available()
        except Exception:
            return False
    

    def _encode(self, texts: List[str]) -> np.ndarray:
        if self.cfg.mode == "tfidf":
            from sklearn.feature_extraction.text import TfidfVectorizer
            vect = TfidfVectorizer(max_features=20000, ngram_range=(1, 2))
            X = vect.fit_transform(texts).astype(np.float32)
            arr = X.toarray()
            if self.cfg.normalize:
                denom = np.linalg.norm(arr, axis=1, keepdims=True) + 1e-9
                arr = arr / denom
            return arr.astype(np.float32)
        
        if self.cfg.mode == "e5":
            texts = [f"passage: {t}" for t in texts]

        arr = self._model.encode(
            texts,
            batch_size=max(64, self.cfg.batch_size),
            convert_to_numpy=True,
            normalize_embeddings=self.cfg.normalize,
            show_progress_bar=False,
        ).astype(np.float32)
        return arr
    
    def vectorize_chunks(self, chunks: List[Chunk]) -> List[Dict]:
        texts = [str(ch.get("text", "")) for ch in chunks]
        if not texts:
            return []
        vecs = self._encode(texts)
        out: List[Dict] = []
        for ch, vec in zip(chunks, vecs):
            out.append({
                **ch, 
                "embedding": vec.tolist(),
                "dim": int(vec.shape[0]),
                "model": self.cfg.mode
            })
        return out
    
    def vectorize_sentences(self, sentences: List[str], meta: Optional[List[Dict]] = None) -> List[Dict]:
        if not sentences:
            return []
        vecs = self._encode(sentences)
        out: List[Dict] = []
        for i, v in enumerate(vecs):
            item = {"text": sentences[i], "embedding": v.tolist(), "dim": int(v.shape[0]), "model": self.cfg.mode}
            if meta and  i < len(meta):
                item.update(meta[i])
            out.append(item)
        return out
