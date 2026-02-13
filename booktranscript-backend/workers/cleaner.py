# workers/cleaner.py
from __future__ import annotations
import re
import html
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class CleanerPolicy:
    name: str
    code_hint_ratio_cut: float
    drop_fig: bool
    drop_code_heads: bool
    drop_code_hints: bool
    min_code_block_lines: int = 2
    indent_code_spaces: int = 4
    symbol_ratio_cut_line: float = 0.45
    symbol_ratio_cut_block: float = 0.60
    drop_fenced_code: bool = True
    drop_repl_blocks: bool = True
    drop_tracebacks: bool = True
    drop_tables: bool = True
    drop_assignments_single: bool = False


class TextCleaner:
    # --- Minimalne, ustalone regexy do normalizacji prozy ---
    _RE_SOFTS = re.compile(r"[\u00AD\u200B\uFEFF]")  # soft hyphen / zero-width
    _RE_TRAIL_HYPH_NL = re.compile(r"(\w)-\s*\n\s*(\w)")  # dehyfenizacja
    _RE_JOIN_NO_PUNCT_NL = re.compile(r"(?<![\.!?:;])\s*\n\s*(?=[a-z(“\"'\[\(])")  # łączenie łamań bez kropki
    _RE_HTML_ENTITIES = re.compile(r"&(?:nbsp|amp|lt|gt|quot|apos);")  # encje HTML
    _RE_MULTI_NL = re.compile(r"\n\s*\n+")  # puste linie

    # Heurystyka „codey” (na potrzeby kompaktowania kodu)
    _RE_CODEY_LINE = re.compile(
        r"[{}\[\]\(\);=:></*\\]|^\s*(def|class|for|while|if|elif|else|try|except|import|from|return)\b"
    )
    _RE_CODE_BLOCK_SPLIT = re.compile(r"\n{2,}")

    # Splitter zdań + skróty (żeby nie ciął po „np.”)
    _ABBR = (
        r"np|itp|itd|tj|m\.in|dr|prof|mgr|inż|hab|al|ul|pl|św|r|ryc|rys|nr|str|tzn|ok|ur|zm|ang|fr|niem|hiszp|"
        r"mr|mrs|ms|inc|co|e\.g|i\.e|vs|etc"
    )
    _RE_ABBR_END = re.compile(rf"(?:\b(?:{_ABBR})\.)$", re.I)
    _RE_SENT_BOUNDARY = re.compile(r"(?<=[.!?])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ0-9])")


    @staticmethod
    def compact_pdf_text(text: str) -> str:
        if not text:
            return ""
        t = html.unescape(text)
        t = t.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'")
        t = t.replace("\u2013", "-").replace("\u2014", " - ")
        t = TextCleaner._RE_SOFTS.sub("", t)
        t = TextCleaner._RE_TRAIL_HYPH_NL.sub(r"\1\2", t)
        t = TextCleaner._RE_JOIN_NO_PUNCT_NL.sub(" ", t)
        t = TextCleaner._RE_HTML_ENTITIES.sub(" ", t)

        t = re.sub(r",\s*\n\s*", ", ", t)
        t = re.sub(r"\n\s*,", ",", t)
        t = re.sub(r"([\(\[\{])\s*\n\s*", r"\1", t)
        t = re.sub(r"\s*\n\s*([\)\]\}])", r"\1", t)
        t = re.sub(r"\n\s*(?=[\d\]\}\),:\+\-\*/])", " ", t)
        t = re.sub(r"\s+([,;:\.\)\]\}!?\%])", r"\1", t)
        t = re.sub(r"([\(\[\{])\s+", r"\1", t)
        t = re.sub(r"n\s*p\s*[\.\s\n]+\s*e\s*y\s*e\s*[\s\n]*\(\s*([\d\s,]+)\s*\)", r"np.eye(\1)", t, flags=re.I)
        t = re.sub(r"n\s*p\s*[\.\s\n]+\s*a\s*r\s*r\s*a\s*y\s*[\s\n]*\(", r"np.array(", t, flags=re.I)
        t = re.sub(r"\bw\s*\.?\s*r\s*\.?\s*t\s*\.?\b", "w.r.t.", t, flags=re.I)
        t = re.sub(r"\s*\n\s*(:|;)", r"\1", t)
        t = re.sub(r"\s*\n\s*(∂|∇)\s*\n\s*", r" \1 ", t)
        t = re.sub(r"\s*\n\s*(∂|∇)", r" \1", t)
        t = re.sub(r"(∂|∇)\s*\n\s*", r"\1 ", t)
        t = re.sub(r"([A-Za-z])\s*\n\s*(\d)", r"\1_\2", t)
        t = re.sub(r"(\d)\s*\n\s*(\d)", r"\1\2", t)

        def _collapse_numpy_arrays(text: str) -> str:
            out = []
            i = 0
            n = len(text)
            while i < n:
                m = re.search(r"\barray\s*\(\s*\[", text[i:])
                if not m:
                    out.append(text[i:])
                    break
                start = i + m.start()
                out.append(text[i:start])
                j = start
                depth = 0
                inside = []
                while j < n:
                    if text[j:j+6].lower().startswith("array("):
                        inside.append("array(")
                        j += 6
                        continue
                    ch = text[j]
                    if ch == "[":
                        depth += 1
                    elif ch == "]":
                        depth -= 1
                    inside.append(ch)
                    j += 1
                    if depth == 0 and inside and inside[-1] == "]":
                        while j < n and text[j].isspace():
                            j += 1
                        if j < n and text[j] == ")":
                            inside.append(")")
                            j += 1
                        break
                block = "".join(inside)
                block = re.sub(r"\s*\n\s*", " ", block)
                block = re.sub(r"\s{2,}", " ", block)
                block = re.sub(r"\s+([,\]])", r"\1", block)
                block = re.sub(r"([\[\(])\s+", r"\1", block)
                out.append(block)
                i = j
            return "".join(out)

        t = _collapse_numpy_arrays(t)

        lines = []
        for ln in t.splitlines():
            ln = re.sub(r"(?<=\S)[ \t]{2,}(?=\S)", " ", ln).rstrip()
            lines.append(ln)
        t = "\n".join(lines)
        t = TextCleaner._RE_MULTI_NL.sub("\n\n", t)
        return t.strip()


    @staticmethod
    def compact_code_text(text: str) -> str:
        """Kompaktowanie 'codey': połącz linię w jeden akapit i wyczyść spacje wokół nawiasów/indeksów."""
        if not text:
            return ""
        blocks = TextCleaner._RE_CODE_BLOCK_SPLIT.split(text.strip())
        out = []
        for b in blocks:
            lines = [ln.strip() for ln in b.splitlines() if ln.strip()]
            if not lines:
                continue
            codeish = sum(1 for ln in lines if TextCleaner._RE_CODEY_LINE.search(ln)) >= max(1, int(0.5 * len(lines)))
            joined = " ".join(lines)
            if codeish:
                joined = re.sub(r"\s+([,;:\.\)\]\}!?\%])", r"\1", joined)
                joined = re.sub(r"([\(\[\{])\s+", r"\1", joined)
                joined = re.sub(r"\s*\(\s*", "(", joined)
                joined = re.sub(r"\s*\)\s*", ")", joined)
                joined = re.sub(r"\s*\[\s*", "[", joined)
                joined = re.sub(r"\s*\]\s*", "]", joined)
                joined = re.sub(r"\s*:\s*", ":", joined)
                joined = re.sub(r"[ \t]{2,}", " ", joined)
            out.append(joined.strip())
        return "\n\n".join(out).strip()

    # ------------------ Segmentacja i filtracja ------------------

    def split_sentences(self, text: str) -> List[str]:
        """Prosty splitter zdań z obsługą skrótów typu 'np.', 'itp.' itp."""
        if not (text and text.strip()):
            return []
        parts = self._RE_SENT_BOUNDARY.split(text.strip())
        fixed: List[str] = []
        for s in parts:
            s = s.strip()
            if not s:
                continue
            # jeśli poprzednie zdanie kończy się skrótem, doklej
            if fixed and self._RE_ABBR_END.search(fixed[-1]):
                fixed[-1] = (fixed[-1] + " " + s).strip()
            else:
                fixed.append(s)
        return fixed

    def filter_quality_sentences(
        self,
        sentences: List[str],
        min_chars: int = 80,     # trochę podbite progi dla ładniejszych akapitów
        max_chars: int = 260,
        min_alpha_ratio: float = 0.60
    ) -> List[str]:
        out: List[str] = []
        for s in sentences:
            if not s:
                continue
            L = len(s)
            if L < min_chars or L > max_chars:
                continue
            if not s[0].isupper():
                continue
            if not s.rstrip().endswith(('.', '!', '?', '…')):
                continue
            alpha = sum(1 for c in s if c.isalpha())
            if alpha < L * min_alpha_ratio:
                continue
            out.append(s.strip())
        return out

    # ------------------ High-level API ------------------

    def full_clean(self, text: str, assume_code: bool = False) -> str:
        """Pełna normalizacja pojedynczego bloku tekstu."""
        if assume_code:
            return self.compact_code_text(text)
        return self.compact_pdf_text(text)

    def extract_clean_sentences(
        self,
        text: str,
        min_chars: int = 80,
        max_chars: int = 260
    ) -> List[str]:
        clean_text = self.full_clean(text, assume_code=False)
        sentences = self.split_sentences(clean_text)
        quality = self.filter_quality_sentences(sentences, min_chars=min_chars, max_chars=max_chars)
        if quality:
            return quality
        # łagodniejsze progi (fallback)
        relaxed = self.filter_quality_sentences(
            sentences, min_chars=max(60, min_chars - 20), max_chars=max_chars + 60
        )
        if relaxed:
            return relaxed
        # ostateczny fallback: wybierz najdłuższe zdanie spełniające minimalne kryteria końca kropką
        raw = [s for s in self.split_sentences(text) if len(s) >= 50 and s.rstrip().endswith(('.', '!', '?', '…'))]
        return [max(raw, key=len)] if raw else []

    def clean_to_sentences(
        self,
        text: str,
        min_chars: int = 80,
        max_chars: int = 260
    ) -> List[str]:
        return self.extract_clean_sentences(text, min_chars=min_chars, max_chars=max_chars)
