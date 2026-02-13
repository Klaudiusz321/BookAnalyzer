from fastapi import APIRouter, Depends, HTTPException, Body
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from configs import settings
from .utils.user import User
from .utils.helpers import Helpers
from .utils.schemas import ChatPayload
from utils import database as db
import hashlib

from openai import OpenAI

router = APIRouter()
helpers = Helpers()
user = User()

@router.post("/chat")
def chat_analyze(
    payload: ChatPayload = Body(...),
    user_id: str = Depends(user.require_free),
):
    """
    Zadane pytanie nt. jednej książki.
    Zwraca: { answer, sources[], debug, cache }
    """
    if not settings.OPENAI_API_KEY or OpenAI is None:
      raise HTTPException(status_code=500, detail="OpenAI not configured")

    book_id = (payload.book_id or "").strip()
    q = (payload.query or "").strip()
    if not book_id or not q:
      raise HTTPException(status_code=400, detail="book_id and query are required")

    # 0) Autoryzacja: książka musi należeć do usera
    book = db.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="book_not_found")
    if book.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="forbidden")

    # 1) Query expansion słowami kluczowymi z summaries.kind='keywords'
    expanded_q = q
    if payload.expand_with_keywords:
        try:
            kw_row = db.get_summary(book_id, "keywords")
            if kw_row:
                content = kw_row.get("content") or {}
                kws = [t.get("token") for t in (content.get("keywords") or []) if t.get("token")]
                if kws:
                    expanded_q = q + " " + " ".join(kws[:15])
        except Exception:
            pass

    # 2) Retrieval (text search replacing pgvector RPC)
    try:
        rows = db.search_chunks_text(book_id, expanded_q, limit=payload.top_k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"search_chunks failed: {e}")

    if not rows:
        return {
            "answer": "Nie znalazłem pasujących fragmentów w tym dokumencie.",
            "sources": [],
            "debug": {"retrieved": 0},
            "cache": {"hit": False}
        }

    # 3) Dołóż sąsiadów po chunk_index
    got_ids = {r["id"] for r in rows}
    by_index = {r.get("chunk_index"): r for r in rows if r.get("chunk_index") is not None}
    need = set()
    for idx in list(by_index.keys()):
        for d in range(1, payload.neighbors + 1):
            need.add(idx - d)
            need.add(idx + d)

    if need:
        try:
            extra = db.get_chunks_by_indexes(book_id, list(need), limit=2000)
            for r in extra:
                if r["id"] not in got_ids:
                    rows.append(r); got_ids.add(r["id"])
        except Exception:
            pass

    # 4) Passages
    def mk_passage(r: Dict[str, Any]) -> Dict[str, Any]:
        txt = (r.get("text") or "").strip()
        if len(txt) > 1200:
            txt = txt[:1200] + " ..."
        return {
            "chunk_id": r.get("id"),
            "page": r.get("page_start"),
            "chunk_index": r.get("chunk_index"),
            "text": txt
        }
    passages = [mk_passage(r) for r in rows]

    # 5) Cache po (book_id + query)
    qhash = hashlib.sha256((book_id + "||" + q).encode("utf-8")).hexdigest()
    try:
        cached_ans = db.get_cached_answer(book_id, qhash)
        if cached_ans:
            cached_ans["cache"] = {"hit": True}
            return cached_ans
    except Exception:
        pass

    # 6) OpenAI (ściśle uziemione w tekstach)
    sys_prompt = (
        "You answer strictly from the provided passages of a single book. "
        "Cite page numbers and chunk_index for every claim. "
        "If the answer is not in the passages, say 'Not found in the text.'"
    )
    ctx_blocks = []
    for p in passages[:50]:
        ctx_blocks.append(f"[page {p['page']}, chunk {p['chunk_index']}, id {p['chunk_id']}]\n{p['text']}")
    ctx = "\n\n".join(ctx_blocks)

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    comp = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": f"QUESTION: {q}\n\nPASSAGES:\n{ctx}\n\nAnswer with citations."}
        ],
        temperature=0.1
    )
    answer_text = comp.choices[0].message.content.strip()

    # 7) Źródła (pokazujemy to co daliśmy do kontekstu)
    sources = []
    for p in passages[:20]:
        snippet = p["text"][:160] + ("..." if len(p["text"]) > 160 else "")
        sources.append({
            "chunk_id": p["chunk_id"],
            "page": p["page"],
            "chunk_index": p["chunk_index"],
            "snippet": snippet
        })

    out = {
        "answer": answer_text,
        "sources": sources,
        "debug": {"retrieved": len(rows), "used_model": "gpt-4.1-mini"},
        "cache": {"hit": False},
    }

    # 8) Cache + log aktywności (best-effort)
    try:
        db.insert_cached_answer(book_id, qhash, out)
    except Exception:
        pass
    try:
        user.log_activity(user_id, action="chat_answered", target=book_id, details={"retrieved": len(rows)})
    except Exception:
        pass

    return out