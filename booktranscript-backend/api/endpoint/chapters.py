# api/endpoint/chapters.py
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Any, List, Dict, Optional
from configs import settings
from .utils.user import User
from .utils.helpers import Helpers
from utils import database as db

router = APIRouter()
user = User()
helpers = Helpers()

@router.get("/chapters")
def get_chapters(
    book_id: str = Query(..., description="UUID książki"),
    user_id: str = Depends(user.require_free),
):
    # 0) Autoryzacja zasobu: książka musi należeć do usera
    book = db.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="book not found")
    if book.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="forbidden")
    title = book.get("title") or "Untitled"

    # 1) Liczba stron (ostatni plik)
    pages_count: Optional[int] = None
    try:
        f = db.get_latest_file(book_id)
        if f:
            pages_count = f.get("pages")
    except Exception:
        pass

    # 2) Rozdziały ze struktur (summaries)
    chapters: List[Dict[str, Any]] = []
    try:
        rows = db.get_summaries_by_kinds(book_id, ["sections", "chapters", "chapter_map"])
        if rows:
            content = rows[0].get("content") or {}
            raw_list = []
            if isinstance(content, dict):
                if isinstance(content.get("sections"), list):
                    raw_list = content["sections"]
                elif isinstance(content.get("chapters"), list):
                    raw_list = content["chapters"]
                elif isinstance(content.get("items"), list):
                    raw_list = content["items"]
            elif isinstance(content, list):
                raw_list = content

            for i, item in enumerate(raw_list):
                if not isinstance(item, dict):
                    continue
                title_i = item.get("title") or item.get("name") or f"Section {i+1}"
                p = (
                    item.get("page") or item.get("page_start") or
                    item.get("startPage") or item.get("start_page")
                )
                try:
                    p = int(p) if p is not None else None
                except Exception:
                    p = None
                chapters.append({
                    "id": str(item.get("id") or f"section-{i+1}"),
                    "title": str(title_i),
                    "page": p
                })
    except Exception:
        pass

    # 3) Fallback: heurystyka z chunks (gdy brak z summaries)
    if not chapters:
        try:
            chunk_rows = db.get_chunks(book_id, limit=2000, order_asc=True)
            import re
            hdr_re = re.compile(r"^\s*(chapter|rozdzia[łl]|part|section)\b[\s.:#\d]*", re.I)
            upper_re = re.compile(r"^[A-Z0-9][A-Z0-9 \-,:]{6,}$")
            seen_pages = set()
            for i, r in enumerate(chunk_rows):
                txt = (r.get("text") or "").strip()
                first_line = txt.splitlines()[0].strip() if txt else ""
                is_header = bool(hdr_re.match(first_line)) or bool(upper_re.match(first_line))
                if is_header:
                    p = r.get("page_start")
                    if p is not None and p in seen_pages:
                        continue
                    chapters.append({
                        "id": f"auto-{r.get('chunk_index', i)}",
                        "title": first_line[:120] or f"Section {len(chapters)+1}",
                        "page": p
                    })
                    if p is not None:
                        seen_pages.add(p)
            if not chapters and chunk_rows:
                p0 = chunk_rows[0].get("page_start")
                chapters = [{"id": "auto-1", "title": "Start", "page": p0}]
        except Exception:
            pass

    return {
        "docTitle": title,
        "pagesCount": pages_count,
        "chapters": chapters
    }
