from api.endpoint.utils.helpers import Helpers
from api.endpoint.utils.user import User
from typing import Optional
from fastapi import  APIRouter, HTTPException, UploadFile, File, HTTPException, Form,  BackgroundTasks, Depends
from pathlib import Path
from configs import settings

import uuid
import os 

user = User()
helpers = Helpers()
router = APIRouter()

@router.post("/ingest")
async def ingest(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    query: Optional[str] = Form(None),
    user_id: str = Depends(user.require_premium),  # user_id już sprawdzony i zwrócony
):

    
    if not file.filename.lower().endswith((".pdf", ".epub", ".pdfx")):
        raise HTTPException(status_code=400, detail="Only PDF/EPUB files are supported.")

    local_path = helpers._save_local(file)
    sha = helpers._sha256_file(local_path)
    inferred_title = title or Path(file.filename).stem

    book_id: Optional[str] = None
    job_id = uuid.uuid4().hex

    book_id = helpers.supa_insert_book(user_id=user_id, title=inferred_title, source_sha256=sha)
    if not book_id:
        raise HTTPException(status_code=500, detail="Cannot create book record in database.")
    
    # Log activity: book uploaded
    user.log_activity(
        user_id=user_id,
        action="book_uploaded",
        target=book_id,
        details={
            "title": inferred_title,
            "filename": file.filename,
            "size_mb": round(os.path.getsize(local_path) / (1024 * 1024), 2),
            "has_query": bool(query)
        },
        status="processing"
    )
    
    helpers.supa_job_upsert(job_id, book_id, "ingest", "processing", 5, "summary generation")

    # 1) policz TYLKO summary
    res = helpers.ENHANCED_PROCESSOR.process_book(str(local_path), query=query, until="summary")
    if res.get("error"):
        helpers.supa_job_upsert(job_id, book_id, "ingest", "error", 100, "no results")
        helpers.supa_update_book_status(book_id, "failed")
        # Log activity: processing failed
        user.log_activity(
            user_id=user_id,
            action="book_processing_failed",
            target=book_id,
            details={"title": inferred_title, "error": res.get("error")},
            status="error"
        )
        raise HTTPException(status_code=400, detail=res["error"])

    # Log activity: summary generated successfully
    user.log_activity(
        user_id=user_id,
        action="summary_generated",
        target=book_id,
        details={
            "title": inferred_title,
            "summary_length": len(res.get("summary_text", "")),
            "sections": len(res.get("section_summaries", []))
        },
        status="ok"
    )

    # 2) szybka odpowiedź do frontu
    response = {
        "book_id": book_id,
        "job_id": job_id,
        "status": "summary_ready",
        "summary_text": res["summary_text"],
        "section_summaries": res["section_summaries"],
    }

    # 3) reszta w tle
    background_tasks.add_task(
        helpers._finish_ingest_after_summary,
        book_id, job_id, local_path, sha, inferred_title, res
    )
    return response


@router.post("/preview")
async def preview(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    query: Optional[str] = Form(None),
    user_id: str = Depends(user.require_free)
):
    
    FREE_LIMITS = getattr(settings, "FREE_LIMITS", {
    "max_file_mb": 25,          
    "max_preview_pages": 100,     
})

    

    if not file.filename.lower().endswith((".pdf")):
        raise HTTPException(status_code=400, detail="Only PDF/EPUB files are supported.")

    local_path = helpers._save_local(file)
    max_file_mb = FREE_LIMITS["max_file_mb"]
    file_size = os.path.getsize(local_path) / (1024 * 1024)
    if file_size > max_file_mb:
        raise HTTPException(status_code=403, detail="Free user can upload {max_file_mb} MB.")
    pdf_prcessor = helpers.ENHANCED_PROCESSOR.pdf_processor
    pages = pdf_prcessor.extract_pages(str(local_path))
    max_preview_pages = FREE_LIMITS["max_preview_pages"]
    if len(pages) > max_preview_pages:
        raise HTTPException(status_code=403, detail=f"Free users can preview up to {max_preview_pages} pages.")
    sha = helpers._sha256_file(local_path)
    inferred_title = title or Path(file.filename).stem

    book_id: Optional[str] = None
    job_id = uuid.uuid4().hex

    # 1) policz TYLKO summary
    res = helpers.ENHANCED_PROCESSOR.process_book(str(local_path), query=query, until="summary")
    if res.get("error"):
        raise HTTPException(status_code=400, detail=res["error"])

    # 2) szybka odpowiedź do frontu
    response = {
        "book_id": book_id,
        "job_id": job_id,
        "status": "summary_ready",
        "summary_text": res["summary_text"],
        "section_summaries": res["section_summaries"],
    }

    # 3) reszta w tle
    background_tasks.add_task(
        helpers._finish_ingest_after_summary,
        book_id, job_id, local_path, sha, inferred_title, res
    )
    return response