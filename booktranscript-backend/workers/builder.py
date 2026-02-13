# workers/summarizer/builder.py
from __future__ import annotations
from typing import List, Dict, Optional, Tuple
import numpy as np
import textwrap


from workers.summarizer.router import SummaryRouter, RouterConfig
from workers.best_sentence import BestSentence, BestSentenceConfig
from workers.vectorize import TextVectorizer
from workers.cleaner import TextCleaner


try:
    from workers.summarizer.relevence import QueryRelevance, QueryRelevanceConfig
    _HAS_QREL = True
except Exception:
    _HAS_QREL = False


class Builder:
    @staticmethod
    def _order_by_source_then_similarity(selected_sents: List[str],
                                         selected_doc_ids: List[int],
                                         vec: TextVectorizer) -> List[str]:
       
        if not selected_sents:
            return []

        embs = vec.vectorize_sentences(selected_sents)
        E = np.array([e["embedding"] for e in embs], dtype=np.float32)
       
        norms = np.linalg.norm(E, axis=1, keepdims=True) + 1e-8
        E = E / norms

        groups: Dict[int, List[int]] = {}
        for i, d in enumerate(selected_doc_ids):
            groups.setdefault(int(d), []).append(i)

        ordered_idx: List[int] = []
        for _, idxs in sorted(groups.items(), key=lambda kv: kv[0]):  
            if len(idxs) <= 2:
                ordered_idx.extend(idxs)
                continue

            start = max(idxs, key=lambda i: len(selected_sents[i]))
            used = {start}
            path = [start]
            while len(path) < len(idxs):
                last = path[-1]

                best_j, best_sim = None, -2.0
                for j in idxs:
                    if j in used:
                        continue
                    sim = float(E[last] @ E[j])
                    if sim > best_sim:
                        best_sim = sim
                        best_j = j
                if best_j is None:
                    break
                path.append(best_j)
                used.add(best_j)
            ordered_idx.extend(path)

        return [selected_sents[i] for i in ordered_idx]

    @staticmethod
    def paragraphize(sentences: List[str],
                     max_sent_per_para: int = 4,
                     wrap: int = 100) -> str:
        if not sentences:
            return ""
        paras, buf = [], []
        for s in sentences:
            s = (s or "").strip()
            if not s:
                continue
           
            if not s.endswith(('.', '!', '?', '…')):
                s += '.'
            buf.append(s)
            if len(buf) >= max_sent_per_para:
                paras.append(" ".join(buf))
                buf = []
        if buf:
            paras.append(" ".join(buf))
        return "\n\n".join(textwrap.fill(p, width=wrap, replace_whitespace=False) for p in paras)

    @staticmethod
    def build_page_sentences(
        chunks: List[Dict],
        keywords: List[str],
        vec: TextVectorizer,
        query: Optional[str] = None,
        kw_weight: float = 0.12,
        topk_shortlist: int = 12,
    ) -> List[Dict]:

        reducer = BestSentence(
            vec=vec,
            cfg=BestSentenceConfig(
                shortlist_k=topk_shortlist,
                return_k=2,
                use_mmr=True,
                mmr_diversity=0.45,
                w_sem=0.70, w_idf=0.30,
                w_keywords=kw_weight,
                w_numeric=0.05,
                w_position=0.03,
                w_length=0.02,
                hard_filter_noise=True,
            )
        )

        total = len(chunks)
        hits = 0
        print(f"🔍 Debug: Extracting best sentences from {total} pages...")

        for i, ch in enumerate(chunks):
            text = ch.get("text", "") or ""
            result = reducer.reduce_page(text, keywords=keywords, query=query) or {}

            # zachowaj pełny wynik (przyda się w sekcjach)
            ch["best_prose"] = result.get("best_prose")
            ch["best_code"]  = result.get("best_code")
            ch["page_candidates_prose"] = result.get("page_candidates_prose") or []
            ch["page_candidates_code"]  = result.get("page_candidates_code")  or []

            # wybór „best_sentence” zależnie od typu chunku (domyślnie prose)
            ctype = (ch.get("content_type") or "prose").lower()
            if ctype == "code":
                ch["best_sentence"]   = ch["best_code"] or result.get("best")
                ch["page_candidates"] = ch["page_candidates_code"]
            elif ctype == "prose":
                ch["best_sentence"]   = ch["best_prose"] or result.get("best")
                ch["page_candidates"] = ch["page_candidates_prose"]
            else:  # mixed/semi
                # rozsądny miks 1+1, a jak brak – cokolwiek jest
                prose = ch["page_candidates_prose"]
                code  = ch["page_candidates_code"]
                ch["best_sentence"]   = ch["best_prose"] or ch["best_code"] or result.get("best")
                ch["page_candidates"] = (prose[:1] + code[:1]) or (prose or code)

            if ch.get("best_sentence"):
                hits += 1
                if i:
                    pg = ch.get("page_number", i + 1)
                    print(f"   Page {pg}: '{str(ch['best_sentence'])[:60]}...'")
            elif i:
                pg = ch.get("page_number", i + 1)
                print(f"   Page {pg}: No best sentence found")

            if (i + 1) % 20 == 0 or i == total - 1:
                total_cands = sum(len(c.get("page_candidates", [])) for c in chunks)
                print(f"   debug: page_candidates total so far = {total_cands}")

        print("🔍 Debug: Page sentence extraction complete:")
        print(f"   Pages total: {total}")
        print(f"   Pages with best sentences: {hits}")
        print(f"   Success rate: {hits/max(1,total):.1%}")

        return chunks


    @staticmethod
    def _sent_vectors(sents: List[str], vec: TextVectorizer) -> np.ndarray:
        """Batch embed zdań (E5) → np.ndarray [n, d]."""
        if not sents:
            return np.zeros((0, 0), dtype=np.float32)
        embs = vec.vectorize_sentences(sents)
        return np.array([e["embedding"] for e in embs], dtype=np.float32)

    @staticmethod
    def _relevance(q_vec: Optional[np.ndarray], sent_vecs: np.ndarray) -> np.ndarray:
        if q_vec is None or sent_vecs.size == 0:
            return np.ones((sent_vecs.shape[0],), dtype=np.float32)
        if _HAS_QREL:
            cfg = QueryRelevanceConfig(assume_normalized=True, rescale="shift", normalize_output=False)
            qrel = QueryRelevance(cfg)
            return qrel.scores(q_vec, sent_vecs).astype(np.float32)
        # fallback: surowy kosinus (embedy znormalizowane → dot product)
        return (sent_vecs @ q_vec.astype(np.float32)).astype(np.float32)

    @staticmethod
    def section_summary_from_pages(
        sections: List[Dict],
        vec: TextVectorizer,
        q_vec: Optional[np.ndarray] = None,
        k_min: int = 3,
        k_max: int = 8,
        prune_sections: bool = True,
    ) -> List[List[str]]:
    
        print(f"🔍 Debug: Creating section summaries from pages (k_min={k_min}, k_max={k_max})...")

        # (opcjonalnie) odfiltruj słabe sekcje jeszcze PRZED streszczeniem
        secs = sections
        if prune_sections:
            try:
                secs = TextCleaner.clean_to_sentences(
                    sections,
                    sentence_field="best_sentence",
                    min_sentences=3,
                    min_sentence_len=40,
                    dupe_jaccard=0.88,
                    max_dupe_ratio=0.5,
                )
                print(f"   Sections after prune: {len(secs)}/{len(sections)}")
            except Exception:
                pass

        out: List[List[str]] = []
        sections_with_content = 0
        config = RouterConfig()
        sumarry_router = SummaryRouter(config)

        for i, sec in enumerate(secs):
            chunks_in_sec = sec.get("chunks", [])
            types = [ (c.get("content_type") or "prose").lower() for c in chunks_in_sec ]
            code_ratio = (sum(1 for t in types if t == "code") / max(1, len(types)))

            if code_ratio >= 0.6:
                # sekcja kodowa → bierzemy kod
                sents = sum((c.get("page_candidates_code") or [] for c in chunks_in_sec), [])
                if not sents:
                    sents = [c.get("best_code") for c in chunks_in_sec if c.get("best_code")]
            elif code_ratio <= 0.4:
                # sekcja prozowa → bierzemy prozę
                sents = sum((c.get("page_candidates_prose") or [] for c in chunks_in_sec), [])
                if not sents:
                    sents = [c.get("best_prose") for c in chunks_in_sec if c.get("best_prose")]
            else:
                # sekcja mieszana → lekkie zbalansowanie 1:1
                prose = sum((c.get("page_candidates_prose") or [] for c in chunks_in_sec), [])
                code  = sum((c.get("page_candidates_code")  or [] for c in chunks_in_sec), [])
                # przeplatanie (zip) + dokończenie reszty
                mixed = []
                for a,b in zip(prose, code):
                    mixed += [a,b]
                mixed += prose[len(code):] + code[len(prose):]
                sents = mixed or [c.get("best_sentence") for c in chunks_in_sec if c.get("best_sentence")]
            if not sents:
                sents = [ch.get("best_sentence") for ch in sec.get("chunks", []) if ch.get("best_sentence")]
                if not sents:
                    out.append([])  # zachowaj alignment sekcji
                    if i:
                        title = sec.get("title", "Unknown")[:30]
                        print(f"   Section {i+1}: '{title}...' → No sentences")
                    continue

            sections_with_content += 1

            if len(sents) <= k_max:
                out.append(sents)
                if i:
                    title = sec.get("title", "Unknown")[:30]
                    print(f"   Section {i+1}: '{title}...' → {len(sents)} sentences (all)")
                continue

            # MMR z relewancją do q_vec
            try:
                V = Builder._sent_vectors(sents, vec)
                rel = Builder._relevance(q_vec, V)
                sal = np.ones_like(rel, dtype=np.float32)

                k = max(k_min, min(k_max, len(sents)))
                idx = sumarry_router.select(V, rel, sal, k=k)
                selected_indicaes = sorted(set(idx))
                selected = [sents[j] for j in selected_indicaes]
                out.append(selected)

                if i:
                    title = sec.get("title", "Unknown")[:30]
                    print(f"   Section {i+1}: '{title}...' → {len(sents)} → {len(selected)} (MMR)")
            except Exception as e:
                print(f"🚨 Warning: MMR failed for section {i+1}, using first {k_max} sentences: {e}")
                out.append(sents[:k_max])

        print("🔍 Debug: Section summary generation complete:")
        print(f"   Sections with content: {sections_with_content}/{len(secs)}")
        total = sum(len(s) for s in out)
        print(f"   Total section summary sentences: {total}")
        return out

    @staticmethod
    def global_summary_from_pages(chunks_with_best,
                                  vec,
                                  q_vec=None,
                                  target=60,
                                  as_text: bool = False,
                                  wrap: int = 100,
                                  max_sent_per_para: int = 4):
        # 1) Zbierz kandydatów z każdej strony
        sents, doc_ids = [], []
        for c in chunks_with_best:
            ctype = (c.get("content_type") or "prose").lower()
            if ctype == "code":
                cand = c.get("page_candidates_code") or ([] if not c.get("best_code") else [c["best_code"]])
            elif ctype == "prose":
                cand = c.get("page_candidates_prose") or ([] if not c.get("best_prose") else [c["best_prose"]])
            else:  # semi
                p = c.get("page_candidates_prose") or ([] if not c.get("best_prose") else [c["best_prose"]])
                k = c.get("page_candidates_code")  or ([] if not c.get("best_code")  else [c["best_code"]])
                cand = (p[:1] + k[:1]) or (p or k)

            for s in cand:
                sents.append(s)
                # Enhanced page number handling for doc_id
                page_num = c.get("page_number", 0)
                try:
                    if isinstance(page_num, str) and 'semantic_' in page_num:
                        # Extract number from semantic_X format
                        doc_id = int(page_num.split('_')[-1])
                    else:
                        doc_id = int(page_num)
                except (ValueError, TypeError, IndexError):
                    doc_id = 0  # Fallback
                doc_ids.append(doc_id)

        print(f"🔍 Debug: Global pool size: {len(sents)} (target={target})")
        if len(sents) == 0:
            return "" if as_text else []

        if len(sents) <= target:
            # mało zdań – opcjonalnie zrób od razu tekst
            if as_text:
                ordered = Builder._order_by_source_then_similarity(sents, doc_ids, vec)
                return Builder.paragraphize(ordered, max_sent_per_para=max_sent_per_para, wrap=wrap)
            return sents

        # 2) Embedy
        V = Builder._sent_vectors(sents, vec)
        rel = Builder._relevance(q_vec, V)
        sal = np.ones_like(rel, dtype=np.float32)

        # 3) Hybrid + MMR + per-doc-cap
        config = RouterConfig(
            max_sentences=target,
            per_doc_cap_ratio=0.4,   
        )
        router = SummaryRouter(config)

        selected_idx: List[int] = []
        try:
            idx = router(
                sentences=sents,
                sent_vecs=V,
                query_vec=q_vec,
                doc_ids=doc_ids
            )
            selected_idx = list(idx[:target])
        except Exception:
            # fallback do prostego select(...)
            idx = router.select(V, rel, sal, k=target)
            # miękki doc-cap
            cap = max(1, int(target * 0.4))
            used = {}
            out_idx = []
            for i in idx:
                d = doc_ids[i]
                if used.get(d, 0) >= cap:
                    continue
                out_idx.append(i)
                used[d] = used.get(d, 0) + 1
                if len(out_idx) >= target:
                    break
            selected_idx = out_idx

        selected_sents = [sents[i] for i in selected_idx]
        selected_doc_ids = [doc_ids[i] for i in selected_idx]
        print(f"🔍 Debug: Router picked {len(selected_sents)} / {len(sents)}")

        if not as_text:
            # opcjonalnie uporządkuj kolejność nawet dla listy
            ordered = Builder._order_by_source_then_similarity(selected_sents, selected_doc_ids, vec)
            return ordered

        # Tekst: uporządkuj i złóż w akapity
        ordered = Builder._order_by_source_then_similarity(selected_sents, selected_doc_ids, vec)
        final_text = Builder.paragraphize(ordered, max_sent_per_para=max_sent_per_para, wrap=wrap)
        return final_text
