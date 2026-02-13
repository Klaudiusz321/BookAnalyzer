from __future__ import annotations
from dataclasses import dataclass
from typing import List, Sequence, Tuple, Optional, Union
import re
import numpy as np

try:
    # jeśli masz nasz cleaner – skorzystaj z jego lepszego dzielenia i filtrów
    from workers.cleaner import TextCleaner
    _HAS_CLEANER = True
except Exception:
    _HAS_CLEANER = False

# ---- inteligentny splitter (EN) ----
# Lista skrótów dla sprawdzenia
_ABBR_LIST = ["Mr", "Mrs", "Ms", "Dr", "Prof", "Sr", "Jr", "Fig", "Eq", "Ch", "Sec", "Dept", "Univ", "Inc", "Ltd", "vs", "etc", "e.g", "i.e"]

# granica zdania: . ! ? + whitespace + duża litera lub nawias,
# ale NIE po skrócie, NIE między cyframi (3.14), NIE przy wielokropku
_SENT_BOUNDARY = re.compile(
    r"(?<!\b[A-Z]\.)"       # nie po inicjale "H."
    r"(?<!\.\.)"            # nie po ".." (część "...")
    r"(?<=[.!?])\s+(?=[A-Z(])"
)

def _smart_split(text: str) -> List[str]:
    text = text.strip()
    if not text:
        return []
    
    # chroń wielokropek: zamień "..." na znacznik, rozbij, przywróć
    placeholder = "<<<ELLIPSIS>>>"
    text = text.replace("...", placeholder)
    
    # Znajdź wszystkie potencjalne granice zdań
    import re
    potential_splits = []
    for match in _SENT_BOUNDARY.finditer(text):
        start_pos = match.start()
        # Sprawdź czy przed kropką nie ma skrótu
        before_text = text[:start_pos].split()
        if before_text:
            last_word = before_text[-1].rstrip('.!?')
            if last_word not in _ABBR_LIST:
                potential_splits.append(match.start())
    
    # Rozbij tekst na podstawie znalezionych granic
    parts = []
    last_pos = 0
    for split_pos in potential_splits:
        if split_pos > last_pos:
            parts.append(text[last_pos:split_pos])
        last_pos = split_pos
    
    # Dodaj ostatnią część
    if last_pos < len(text):
        parts.append(text[last_pos:])
    
    # Przywróć wielokropki i oczyść
    out: List[str] = []
    for s in parts:
        s = s.replace(placeholder, "...").strip()
        if s:
            out.append(s)
    
    return out

def _quality_filter(sentences: Sequence[str], min_len: int = 40) -> List[str]:
    out = []
    for s in sentences:
        if len(s) < min_len:            # krótkie “zdania” out
            continue
        if not s[0].isupper():          # zdanie zaczyna się wielką literą
            continue
        if s[-1] not in ('.','!','?'):  # kończy się interpunkcją zdaniową
            continue
        alpha = sum(1 for c in s if c.isalpha())
        if alpha < 0.55 * len(s):       # zbyt symboliczne
            continue
        out.append(s)
    return out

# ---- wektory: E5 jeśli jest, inaczej TF-IDF ----
def _embed_sentences(sentences: Sequence[str]) -> np.ndarray:
    # Spróbuj E5
    try:
        from workers.vectorize import TextVectorizer, VectorizeConfig
        vec = TextVectorizer(VectorizeConfig(mode="e5", normalize=True))
        embs = vec.vectorize_sentences(list(sentences))
        X = np.array([e["embedding"] for e in embs], dtype=np.float32)
        return X
    except Exception:
        pass
    # Fallback: TF-IDF (gęsto, ale wystarczy do lokalnej spójności)
    from sklearn.feature_extraction.text import TfidfVectorizer
    tf = TfidfVectorizer(max_features=30000, ngram_range=(1,2), stop_words='english')
    X = tf.fit_transform(sentences).astype(np.float32)
    # ujednolicamy do gęstej macierzy (uwaga na RAM dla bardzo długich tekstów)
    return (X / (np.linalg.norm(X.toarray(), axis=1, keepdims=True) + 1e-9)).toarray()

def _adjacent_mean_cos(X: np.ndarray) -> float:
    if len(X) < 2:
        return 1.0
    # X już znormalizowane (E5 normalize=True; TF-IDF znormalizowaliśmy powyżej)
    sims = np.sum(X[:-1] * X[1:], axis=1)
    return float(np.mean(sims)) if sims.size else 1.0

def _windowed_mean_cos(X: np.ndarray, w: int) -> float:
    n = len(X)
    if n < 2:
        return 1.0
    if w < 2:
        return _adjacent_mean_cos(X)
    scores = []
    for i in range(n - 1):
        j = min(n, i + w)
        scores.append(float(np.mean(np.sum(X[i:j-1] * X[i+1:j], axis=1))))  # średnia adj. w oknie
    return float(np.mean(scores)) if scores else 1.0

@dataclass(slots=True)
class CoherencyConfig:
    max_features: int = 30000         # używane tylko w fallback TF-IDF
    window_size: int = 5              # większe okno = łagodniej
    coherence_threshold: float = 0.35 # sensowny próg dla E5
    min_sentence_length: int = 40     # filtr jakości zdań

class CoherencyEvaluator:
    """
    Coherence = średnie podobieństwo sąsiednich zdań.
    - Inteligentny split (lub TextCleaner.clean_to_sentences, jeśli dostępny).
    - Wektory: E5 normalize=True (lepsze semantycznie), fallback TF-IDF.
    - Dwie metryki: adjacent mean + windowed mean; overall = ich średnia.
    """

    def __init__(self, cfg: CoherencyConfig | None = None):
        self.cfg = cfg or CoherencyConfig()

    # public API zgodne z Twoim
    def segment_coherence(self, text: str) -> float:
        sents = self._prepare_sentences(text)
        if len(sents) < 2:
            return 1.0
        X = _embed_sentences(sents)
        return _adjacent_mean_cos(X)

    def windowed_coherence(self, sentences: List[str] | None = None, text: str | None = None) -> float:
        if sentences is None:
            sents = self._prepare_sentences(text or "")
        else:
            sents = self._postfilter_sentences(sentences)
        if len(sents) < 2:
            return 1.0
        X = _embed_sentences(sents)
        return _windowed_mean_cos(X, self.cfg.window_size)

    def evaluate(self, text: str) -> dict:
        sents = self._prepare_sentences(text)
        if not sents:
            return {
                'segment_coherence': 1.0,
                'windowed_coherence': 1.0,
                'overall_coherence': 1.0,
                'is_coherent': True,
                'sentence_count': 0
            }
        X = _embed_sentences(sents)
        seg = _adjacent_mean_cos(X)
        win = _windowed_mean_cos(X, self.cfg.window_size)
        overall = (seg + win) / 2.0
        return {
            'segment_coherence': float(seg),
            'windowed_coherence': float(win),
            'overall_coherence': float(overall),
            'is_coherent': bool(overall >= self.cfg.coherence_threshold),
            'sentence_count': len(sents),
        }

    # ---- helpers ----
    def _prepare_sentences(self, text: str) -> List[str]:
        """Użyj Cleanera jeśli jest; inaczej smart regex splitter + filtr jakości."""
        if _HAS_CLEANER:
            try:
                # czyste zdania, już bez kodu (Twoje najnowsze API)
                sents = TextCleaner().clean_to_sentences(text, policy_name="mixed", min_length=self.cfg.min_sentence_length)
                if sents:
                    return sents
            except Exception:
                pass
        # fallback: nasz splitter + filtry
        raw = _smart_split(text)
        return _quality_filter(raw, min_len=self.cfg.min_sentence_length)

    def _postfilter_sentences(self, sentences: Sequence[str]) -> List[str]:
        # używane, gdy ktoś poda listę zdań „z zewnątrz”
        clean = [s.strip() for s in sentences if isinstance(s, str)]
        return _quality_filter(clean, min_len=self.cfg.min_sentence_length)
