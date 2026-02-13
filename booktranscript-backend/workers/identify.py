# workers/identify.py — compact, code-aware sectioning (EN docs)
from __future__ import annotations
import re
import numpy as np
from typing import List, Dict, Optional
from dataclasses import dataclass
from collections import Counter

Chunk = Dict[str, object]
Section = Dict[str, object]

_RE_CHAPTER = [
    re.compile(r"^\s*(?:chapter|part)\s+(?:[ivxlcdm]+|\d+)\b.*$", re.I),
    re.compile(r"^\s*part\s+[A-Z]\b.*$", re.I),
]
_RE_H1_ALLCAPS = re.compile(r"^[A-Z][A-Z \-–:]{6,}$")
_RE_H1_NUM      = re.compile(r"^\s*\d{1,2}\.\s+[A-Z][\w\-’' ]{5,}$")
_RE_SUB         = re.compile(r"^\s*(?:\d{1,2}\.){2,4}\s+[A-Z0-9][\w\-’' ]{3,}$")
_RE_EXERCISE    = re.compile(r"^\s*(exercise|example|problem|practice|task)\b.*$", re.I)
_RE_APPENDIX    = re.compile(r"^\s*appendix\s+(?:[A-Z]|\d+)\b.*$", re.I)
_RE_BACKMATTER  = re.compile(r"^\s*(references|bibliography|index|glossary)\b.*$", re.I)

_RE_CODE_HEAD = re.compile(r"^\s*(def|class|import|from|#|//|>>> |In \[\d+\]:|Out\[\d+\]:)", re.I)
_RE_CODE_HINT = re.compile(r"np\.|plt\.|torch\.|tf\.|::|==|!=|<=|>=|=>|{|\}|\[|\]|;|\bprint\s*\(", re.I)
_RE_NONALPHA  = re.compile(r"[^A-Za-z]")

_RE_BLACKLINE = re.compile(
    r"(?:table of contents|contents|index|glossary|references|bibliography|copyright|all rights reserved)",
    re.I
)

@dataclass
class Header:
    page: int
    title: str
    level: int  
    kind: str  

@dataclass
class IdentifyConfig:
    running_top_k_lines: int = 2
    running_min_freq: float = 0.08
    min_header_len: int = 8
    max_header_len: int = 120

    min_gap_chunks: int = 5

    topic_window: int = 6
    topic_mad_scale: float = 0.8

    code_line_nonalpha_cut: float = 0.55
    code_score_thr: float = 0.65
    semi_score_thr: float = 0.45

class DocumentStructureIdentifier:
    def __init__(self, cfg: Optional[IdentifyConfig] = None):
        self.cfg = cfg or IdentifyConfig()

    def split(self, chunks: List[Chunk],
              window: Optional[int] = None,
              min_gap_chunks: Optional[int] = None,
              min_section_chunks: int = 4) -> List[Section]:

        if len(chunks) <= 2:
            return [{
                "title": "Document",
                "start_page": int(chunks[0]["page_number"]) if chunks else 1,
                "end_page": int(chunks[-1]["page_number"]) if chunks else 1,
                "chunks": chunks,
                "kind": "document",
            }]

        window = window or self.cfg.topic_window
        min_gap = min_gap_chunks or self.cfg.min_gap_chunks

        running = self._detect_running_headers(chunks)
        headers = self._find_headers(chunks, running)
        headers = self._dedup_headers_by_gap(headers, max_gap_pages=5)

        soft = self._soft_boundaries(chunks)
        topic = self._topic_boundaries(chunks, window=window)

        cuts = self._fuse_boundaries(len(chunks), headers, soft, topic, min_gap)
        
        # Enhanced pages list creation with error handling
        pages = []
        for i, ch in enumerate(chunks):
            page_raw = ch.get("page_number", i + 1) or (i + 1)
            try:
                if isinstance(page_raw, str) and 'semantic_' in page_raw:
                    pages.append(int(page_raw.split('_')[-1]))
                else:
                    pages.append(int(page_raw))
            except (ValueError, TypeError, IndexError):
                pages.append(i + 1)  # Fallback to position-based numbering
        sections = self._build_sections(chunks, cuts, pages, headers, running)
        sections = self._merge_small_sections(sections, min_section_chunks)
        return sections

    # ---------- Running headers ----------
    def _likely_pageno(self, s: str) -> bool:
        s = (s or "").strip().lower()
        return bool(re.match(r"^(?:page\s+)?\d+$", s) or re.match(r"^-\s*\d+\s*-$", s))

    def _detect_running_headers(self, chunks: List[Chunk]) -> set[str]:
        cnt = Counter()
        for ch in chunks:
            text = str(ch.get("text", "") or "")
            lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
            for ln in lines[:self.cfg.running_top_k_lines]:
                if self._likely_pageno(ln) or _RE_BLACKLINE.search(ln):
                    continue
                if len(ln) < self.cfg.min_header_len or len(ln) > self.cfg.max_header_len:
                    continue
                cnt[ln] += 1
        threshold = max(3, int(self.cfg.running_min_freq * max(1, len(chunks))))
        return {ln for ln, n in cnt.items() if n >= threshold}

    # ---------- Header detection ----------
    def _find_headers(self, chunks: List[Chunk], running: set[str]) -> List[Header]:
        found: List[Header] = []
        for ch in chunks:
            txt = str(ch.get("text", "") or "")
            page_raw = ch.get("page_number", 0)
            
            # Enhanced page number handling for different formats
            if isinstance(page_raw, int):
                page = page_raw
            elif isinstance(page_raw, str):
                if page_raw.isdigit():
                    page = int(page_raw)
                elif 'semantic_' in page_raw:
                    # Handle semantic chunk identifiers
                    try:
                        page = int(page_raw.split('_')[-1])
                    except (ValueError, IndexError):
                        page = 0  # Fallback to 0 for invalid formats
                else:
                    page = 0  # Fallback for other string formats
            else:
                page = 0  # Fallback for unexpected types
            top = [ln.strip() for ln in txt.split("\n") if ln.strip()][:6]
            top = [ln for ln in top if ln not in running and not _RE_BLACKLINE.search(ln)]

            h = self._first_match(top, _RE_CHAPTER)
            if h: found.append(Header(page, h, 1, "chapter")); continue
            if top and _RE_APPENDIX.match(top[0]):     found.append(Header(page, top[0], 1, "appendix"));  continue
            if top and _RE_BACKMATTER.match(top[0]):  found.append(Header(page, top[0], 1, "backmatter")); continue
            h1 = self._first_h1(top)
            if h1: found.append(Header(page, h1, 1, "h1")); continue
            sub = self._first_sub(top)
            if sub: found.append(Header(page, sub, 2, "section")); continue
            ex = self._first_exercise(top)
            if ex: found.append(Header(page, ex, 2, "exercise"))
        # collapse immediate duplicates
        dedup: List[Header] = []
        for h in found:
            if not dedup or dedup[-1].title != h.title:
                dedup.append(h)
        return dedup

    def _dedup_headers_by_gap(self, headers: List[Header], max_gap_pages: int = 5) -> List[Header]:
        out, last = [], {}
        for h in headers:
            lp = last.get(h.title)
            if lp is not None and (h.page - lp) <= max_gap_pages:
                continue
            out.append(h); last[h.title] = h.page
        return out

    def _first_match(self, lines: List[str], patterns: List[re.Pattern]) -> Optional[str]:
        for ln in lines:
            if any(p.match(ln) for p in patterns): return ln
        return None

    def _first_h1(self, lines: List[str]) -> Optional[str]:
        for ln in lines:
            if _RE_H1_ALLCAPS.match(ln) or _RE_H1_NUM.match(ln): return ln
        return None

    def _first_sub(self, lines: List[str]) -> Optional[str]:
        for ln in lines:
            if _RE_SUB.match(ln): return ln
        return None

    def _first_exercise(self, lines: List[str]) -> Optional[str]:
        for ln in lines:
            if _RE_EXERCISE.match(ln): return ln
        return None

    # ---------- Soft boundaries (code/exercises) ----------
    def _soft_boundaries(self, chunks: List[Chunk]) -> List[int]:
        idxs = []
        cut_nonalpha = self.cfg.code_line_nonalpha_cut
        for i, ch in enumerate(chunks):
            lines = [ln for ln in str(ch.get("text","") or "").split("\n") if ln.strip()]
            if not lines: continue
            top = lines[:6]
            if any(_RE_EXERCISE.match(ln) for ln in top): idxs.append(i); continue
            code_like = sum(1 for ln in lines[:20] if _RE_CODE_HEAD.match(ln) or _RE_CODE_HINT.search(ln) or self._nonalpha_ratio(ln) > cut_nonalpha)
            if code_like >= 3: idxs.append(i)
        return sorted(set(idxs))

    def _nonalpha_ratio(self, s: str) -> float:
        return sum(1 for ch in s if _RE_NONALPHA.match(ch)) / max(1, len(s))

    # ---------- Topic fallback ----------
    def _topic_boundaries(self, chunks: List[Chunk], window: int) -> List[int]:
        texts = [self._clean_for_semantic(str(ch.get("text","") or "")) for ch in chunks]
        if sum(1 for t in texts if t.strip()) < 3: return []
        from .vectorize import TextVectorizer, VectorizeConfig
        vec = TextVectorizer(VectorizeConfig(mode="e5", normalize=True))
        X = np.array([e["embedding"] for e in vec.vectorize_sentences(texts)], dtype=np.float32)

        def cos(a,b): a=a/(np.linalg.norm(a)+1e-9); b=b/(np.linalg.norm(b)+1e-9); return float(np.dot(a,b))
        sims = []
        n = len(chunks)
        for i in range(n-1):
            a = X[max(0,i-window+1):i+1].mean(axis=0)
            b = X[i+1:min(n,i+1+window)].mean(axis=0)
            sims.append(cos(a,b))
        sims = np.array(sims, dtype=np.float32)
        med = float(np.median(sims)); mad = float(np.median(np.abs(sims-med))) + 1e-9
        thr = med - self.cfg.topic_mad_scale * mad
        return [i for i in range(1, len(sims)-1) if sims[i-1] > sims[i] < sims[i+1] and sims[i] < thr]

    def _clean_for_semantic(self, text: str) -> str:
        out = []
        for ln in text.splitlines():
            if _RE_BLACKLINE.search(ln): continue
            if _RE_CODE_HEAD.match(ln) or _RE_CODE_HINT.search(ln): continue
            if self._nonalpha_ratio(ln) > 0.50: continue
            out.append(ln)
        return "\n".join(out)

    # ---------- Fuse & build ----------
    def _fuse_boundaries(self, n: int, headers: List[Header], soft: List[int], topic: List[int], min_gap: int) -> List[int]:
        hdr_idxs = set()
        for h in headers:
            try:
                page_idx = int(h.page) - 1  # Convert to 0-based index
                hdr_idxs.add(max(0, min(n-1, page_idx)))
            except (ValueError, TypeError):
                # Handle non-integer page numbers (like "semantic_3")
                # Extract numeric part or use position-based fallback
                if isinstance(h.page, str) and 'semantic_' in h.page:
                    try:
                        semantic_num = int(h.page.split('_')[-1]) - 1
                        hdr_idxs.add(max(0, min(n-1, semantic_num)))
                    except (ValueError, IndexError):
                        continue  # Skip invalid page identifiers
                else:
                    continue  # Skip invalid page identifiers
        cand = sorted(set([0] + list(hdr_idxs) + soft + topic + [n-1]))
        fused = [cand[0]]
        for c in cand[1:]:
            if c - fused[-1] < min_gap: continue
            fused.append(c)
        if fused[-1] != n-1: fused[-1] = n-1
        return fused

    def _build_sections(self, chunks: List[Chunk], cuts: List[int], pages: List[int], headers: List[Header], running: set[str]) -> List[Section]:
        page_header = {h.page: h for h in headers}
        sections: List[Section] = []
        for i in range(len(cuts)-1):
            s, e = cuts[i], cuts[i+1]
            sec_chunks = chunks[s:e] if i < len(cuts)-2 else chunks[s:e+1]
            if not sec_chunks: continue
            # Enhanced page number extraction with error handling
            try:
                start_page_raw = sec_chunks[0].get("page_number", pages[s]) or pages[s]
                if isinstance(start_page_raw, str) and 'semantic_' in start_page_raw:
                    start_pg = int(start_page_raw.split('_')[-1])
                else:
                    start_pg = int(start_page_raw)
            except (ValueError, TypeError, IndexError):
                start_pg = s + 1  # Fallback to position-based numbering
            
            try:
                end_page_raw = sec_chunks[-1].get("page_number", pages[e]) or pages[e]
                if isinstance(end_page_raw, str) and 'semantic_' in end_page_raw:
                    end_pg = int(end_page_raw.split('_')[-1])
                else:
                    end_pg = int(end_page_raw)
            except (ValueError, TypeError, IndexError):
                end_pg = e + 1  # Fallback to position-based numbering
            h = page_header.get(start_pg)
            if h:
                title, kind = h.title, h.kind
            else:
                first = str(sec_chunks[0].get("text","") or "")
                top = [ln.strip() for ln in first.split("\n") if ln.strip()][:6]
                top = [ln for ln in top if ln not in running and not _RE_BLACKLINE.search(ln)]
                title = self._first_h1(top) or self._first_sub(top) or (top[0][:120] if top else f"Segment {len(sections)+1}")
                kind = "section" if (_RE_SUB.match(title or "") or _RE_H1_NUM.match(title or "")) else "segment"
            sections.append({"title": title or f"Segment {len(sections)+1}", "start_page": start_pg, "end_page": end_pg, "chunks": sec_chunks, "kind": kind})
        return sections

    def _merge_small_sections(self, sections: List[Section], min_len_chunks: int) -> List[Section]:
        if not sections: return sections
        merged: List[Section] = []
        buf = sections[0]
        for nxt in sections[1:]:
            if len(buf["chunks"]) < min_len_chunks:
                buf = {**buf, "end_page": nxt["end_page"], "chunks": buf["chunks"] + nxt["chunks"], "kind": buf.get("kind") or nxt.get("kind") or "segment"}
            else:
                merged.append(buf); buf = nxt
        merged.append(buf)
        return merged

    # ---------- Code scoring / classification ----------
    def code_score_text(self, text: str) -> float:
        if not text: return 0.0
        lines = [ln for ln in (text.split("\n") if "\n" in text else text.splitlines()) if ln.strip()][:20]
        if not lines: return 0.0
        cut = self.cfg.code_line_nonalpha_cut
        code_like = 0; nonalpha = []
        for ln in lines:
            na = self._nonalpha_ratio(ln); nonalpha.append(na)
            if _RE_CODE_HEAD.match(ln) or _RE_CODE_HINT.search(ln) or na > cut: code_like += 1
        share = code_like / max(1, len(lines))
        mean_na = (sum(nonalpha)/len(nonalpha)) if nonalpha else 0.0
        score = 0.7*share + 0.3*min(1.0, mean_na)
        return float(max(0.0, min(1.0, score)))

    def classify_chunk(self, text: str, code_thr: Optional[float] = None, semi_thr: Optional[float] = None) -> tuple[str, float]:
        code_thr = self.cfg.code_score_thr if code_thr is None else code_thr
        semi_thr = self.cfg.semi_score_thr if semi_thr is None else semi_thr
        s = self.code_score_text(text or "")
        if s >= code_thr: return ("code", s)
        if s >= semi_thr: return ("semi", s)
        return ("prose", s)

    def is_code_chunk(self, text: str, threshold: Optional[float] = None) -> bool:
        thr = self.cfg.code_score_thr if threshold is None else threshold
        return self.code_score_text(text or "") >= thr

    def _is_code_like(self, s: str) -> bool:
        s = (s or "").strip()
        if not s: return False
        return bool(_RE_CODE_HEAD.match(s) or _RE_CODE_HINT.search(s) or self._nonalpha_ratio(s) > self.cfg.code_line_nonalpha_cut)
