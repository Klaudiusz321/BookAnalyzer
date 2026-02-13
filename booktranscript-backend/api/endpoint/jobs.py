from fastapi import HTTPException, APIRouter
from utils import database as db


router = APIRouter()

@router.get("/jobs/{job_id}")
def job_status(job_id: str):
    row = db.get_job(job_id)
    if not row:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "job_id": row.get("job_id"),
        "book_id": row.get("book_id"),
        "type": row.get("type"),
        "status": row.get("status"),
        "progress": row.get("progress"),
        "message": row.get("message"),
        "error": row.get("error"),
        "updated_at": row.get("updated_at") or row.get("created_at"),
    }