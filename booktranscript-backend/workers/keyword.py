from __future__ import annotations
from typing import List, Tuple, Dict
from collections import Counter, defaultdict
import re
import math

# Pozwól na alfanumeryki i myślniki, ale wymagaj co najmniej jednej litery.
_RE_SPLIT = re.compile(r"[^\w\-]+", flags=re.U)
_RE_ALNUM = re.compile(r"^(?=.*[A-Za-zÀ-ÖØ-öø-ÿ])[A-Za-z0-9À-ÖØ-öø-ÿ\-]+$", flags=re.U)

_RE_CODE_LINE = re.compile(
    r"(\bdef\b|\bclass\b|\bimport\b|\bfrom\b|::|==|!=|<=|>=|->|=>|\{|\}|\[|\]|\(|\)|;|\bnp\.|\bplt\.|//|/\*|\*/)"
)
_RE_MOSTLY_NON_ALPHA = re.compile(r"[^A-Za-zÀ-ÖØ-öø-ÿ]")

def _is_codey_line(line: str, nonalpha_cut: float = 0.45) -> bool:
    if _RE_CODE_LINE.search(line):
        return True
    s = line.strip()
    if not s:
        return False
    non_alpha_ratio = sum(1 for ch in s if _RE_MOSTLY_NON_ALPHA.match(ch)) / max(1, len(s))
    return non_alpha_ratio > nonalpha_cut

class AdaptiveKeywordExtractor:
    """
    Adaptacyjny ekstraktor fraz:
      - RAKE-like segmenty + *dodatkowo* sliding n-grams,
      - dynamiczna stoplista z DF i masy TF, ale z ograniczeniem ile wyrzucamy,
      - scoring: RAKE_word_score * IDF * log(1+tf_frazy) * early_boost,
      - dopuszcza unigrama (sensowne jednokrotne hasła).
    """

    def __init__(
        self,
        min_token_len: int = 3,
        min_ngram: int = 1,           # <-- pozwól na unigrama
        max_ngram: int = 6,
        max_df_ratio: float = 0.35,   # łagodniej (było 0.30)
        freq_mass_cut: float = 0.15,  # mniej agresywne odcinanie masy (było 0.25)
        code_nonalpha_cut: float = 0.45,
        use_sliding: bool = True,     # <-- dorzuć sliding n-grams
    ):
        self.min_token_len = min_token_len
        self.min_ngram = min_ngram
        self.max_ngram = max_ngram
        self.max_df_ratio = max_df_ratio
        self.freq_mass_cut = freq_mass_cut
        self.code_nonalpha_cut = code_nonalpha_cut
        self.use_sliding = use_sliding

    # ----------- zdania i tokenizacja -----------

    def _sentences(self, text: str) -> List[str]:
        parts: List[str] = []
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            # linie typowo "kodowe" pomijamy (nie rozbijamy)
            if _is_codey_line(line, self.code_nonalpha_cut):
                continue
            buf: List[str] = []
            for chunk in re.split(r"([.!?])", line):
                if not chunk:
                    continue
                buf.append(chunk)
                if chunk in (".", "!", "?"):
                    sent = "".join(buf).strip()
                    if sent:
                        parts.append(sent)
                    buf = []
            if buf:
                s = "".join(buf).strip()
                if s:
                    parts.append(s)
        return parts

    def _tokenize(self, text: str) -> List[str]:
        toks = [t for t in _RE_SPLIT.split(text) if t]
        # dopuszczaj alfanumeryki z literą (ReLU, L2, GPT-2), filtruj krótkie
        toks = [t for t in toks if len(t) >= self.min_token_len and _RE_ALNUM.match(t)]
        return toks

    # ----------- dynamiczna stoplista -----------

    def _dynamic_stopset(self, sentences: List[str]) -> set:
        sent_tokens: List[List[str]] = []
        df = Counter()
        tf = Counter()
        for s in sentences:
            toks = self._tokenize(s.lower())
            sent_tokens.append(toks)
            for w in set(toks):
                df[w] += 1
            tf.update(toks)

        n_sents = max(1, len(sentences))
        # odetnij zbyt częste: >max_df_ratio ZDAŃ
        stop = {w for w, c in df.items() if (c / n_sents) > self.max_df_ratio}

        # dołóż najczęstsze tokeny do pokrycia części masy TF, ale NIE WIĘCEJ niż 30% słownictwa
        total_tf = sum(tf.values()) or 1
        running = 0
        vocab = len(tf)
        max_stop_cap = int(0.30 * max(1, vocab))  # nigdy nie wyrzucaj >30% słów
        added = 0
        for w, c in tf.most_common():
            if running / total_tf >= self.freq_mass_cut or added >= max_stop_cap:
                break
            if w not in stop:
                stop.add(w); added += 1
            running += c

        # bardzo krótkie odrzucamy w tokenizacji; tu tylko sanity-check:
        stop |= {w for w in tf if len(w) < self.min_token_len}
        return stop

    # ----------- kandydaci: RAKE + sliding -----------

    def _rake_candidates(self, sentences: List[str], stopset: set) -> List[List[str]]:
        phrases: List[List[str]] = []
        for s in sentences:
            toks = self._tokenize(s.lower())
            cur: List[str] = []
            for t in toks:
                if t in stopset:
                    if self.min_ngram <= len(cur) <= self.max_ngram:
                        phrases.append(cur)
                    cur = []
                else:
                    cur.append(t)
            if self.min_ngram <= len(cur) <= self.max_ngram:
                phrases.append(cur)
        return phrases

    def _sliding_candidates(self, sentences: List[str], stopset: set) -> List[List[str]]:
        if not self.use_sliding:
            return []
        phrases: List[List[str]] = []
        for s in sentences:
            toks = [t for t in self._tokenize(s.lower()) if t not in stopset]
            L = len(toks)
            if not L:
                continue
            # n-gramy przesuwne 1..N (bez stopów na brzegach bo już wycięte)
            for n in range(self.min_ngram, self.max_ngram + 1):
                if n > L:
                    break
                for i in range(0, L - n + 1):
                    ph = toks[i:i + n]
                    if self.min_ngram <= len(ph) <= self.max_ngram:
                        phrases.append(ph)
        return phrases

    def _score_phrases(
        self,
        sentences: List[str],
        phrases: List[List[str]],
        earliest_pos: Dict[str, int],
    ) -> List[Tuple[str, float]]:
        # statystyki słów
        df = Counter()
        tf = Counter()
        degree = Counter()

        # DF po zdaniach
        for s in sentences:
            toks = set(self._tokenize(s.lower()))
            for w in toks:
                df[w] += 1
        # TF słów liczymy po całym tekście
        for ph in phrases:
            tf.update(ph)
            for w in set(ph):
                degree[w] += (len(ph) - 1)

        n_sents = max(1, len(sentences))
        # IDF łagodne
        idf = defaultdict(lambda: 0.0)
        for w, c in df.items():
            idf[w] = 1.0 + math.log((1.0 + n_sents) / (1.0 + c))

        # score słowa: RAKE (degree/tf) * IDF
        w_score = {}
        for w in set(tf.keys()) | set(degree.keys()):
            w_score[w] = ((degree[w] + 1.0) / max(1, tf[w])) * idf[w]

        # score frazy: suma(score słów) * boost_długości * log(1+tf_frazy) * early_boost
        phrase_tf = Counter([" ".join(ph) for ph in phrases])
        scores = Counter()
        for ph in phrases:
            key = " ".join(dict.fromkeys(ph))  # bez duplikatów, zachowaj kolejność
            base = sum(w_score[w] for w in set(ph))
            length_boost = 1.0 + math.log(1.0 + len(set(ph)))
            freq_boost = 1.0 + math.log(1.0 + phrase_tf[key])
            # premiuj wcześniejsze pojawienie się w dokumencie (podręczniki)
            pos = earliest_pos.get(key, n_sents)
            early_boost = 1.0 + 0.35 * (1.0 - (pos / n_sents))
            scores[key] += base * length_boost * freq_boost * early_boost

        ranked = scores.most_common()
        return ranked


    def extract(self, text: str, top_k: int) -> List[Tuple[str, float]]:
        sentences = self._sentences(text)
        if not sentences:
            return []
        if top_k is None:
            top_k = max(80, min(1000, int(0.002*len(sentences))))

        stopset = self._dynamic_stopset(sentences)

        # RAKE + sliding (unięte)
        rake_ph = self._rake_candidates(sentences, stopset)
        slide_ph = self._sliding_candidates(sentences, stopset)
        all_ph = rake_ph + slide_ph

        if not all_ph:
            return []

        # earliest position (dla early_boost)
        earliest: Dict[str, int] = {}

        ranked = self._score_phrases(sentences, all_ph, earliest)

        return ranked[:top_k]
