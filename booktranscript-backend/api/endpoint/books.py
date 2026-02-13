# api/endpoint/books.py
from typing import Optional
from fastapi import Depends, HTTPException, APIRouter
from .utils.user import User
from configs import settings
from .utils.helpers import Helpers
from utils import database as db

router = APIRouter()
user = User()
helpers = Helpers()

@router.get("/books")
def list_user_books(
    q: Optional[str] = None,
    analyzed_only: bool = False,
    limit: int = 50,
    offset: int = 0,
    user_id: str = Depends(user.require_free)
):
    # 1) Lista książek użytkownika
    books = db.list_books(user_id, q=q, limit=limit, offset=offset)
    if not books:
        return {"items": [], "limit": limit, "offset": offset, "count": 0}

    ids = [b["id"] for b in books]

    # 2) Zlicz chunki
    chunks_counts = db.count_chunks_for_books(ids)

    # 3) Czy ma summary (kind='summary')
    has_summary = db.has_summary_for_books(ids, kind="summary")

    # 4) Pages (bierz pierwszy najnowszy per book)
    pages_by_book: dict[str, int] = {}
    try:
        files = db.get_files_for_books(ids)
        for f in files:
            bid = f["book_id"]
            if bid not in pages_by_book and f.get("pages") is not None:
                pages_by_book[bid] = f["pages"]
    except Exception:
        pass

    # 5) Ostatni job
    last_jobs = db.get_latest_jobs_for_books(ids)

    # 6) Składanie odpowiedzi
    items = []
    for b in books:
        bid = b["id"]
        job = last_jobs.get(bid) or {}
        items.append({
            "id": bid,
            "title": b.get("title"),
            "status": b.get("status"),
            "created_at": b.get("created_at"),
            "pages": pages_by_book.get(bid),
            "chunks_count": chunks_counts.get(bid, 0),
            "has_summary": bid in has_summary,
            "last_job_status": job.get("status"),
            "last_job_progress": job.get("progress"),
            "last_job_message": job.get("message"),
            "last_job_updated": job.get("updated_at"),
        })

    if analyzed_only:
        items = [x for x in items if x["chunks_count"] > 0 and x["has_summary"]]

    return {"items": items, "limit": limit, "offset": offset, "count": len(items)}