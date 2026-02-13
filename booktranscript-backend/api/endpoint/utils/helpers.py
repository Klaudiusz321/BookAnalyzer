# api/helpers.py
import uuid
import hashlib
import shutil

from time import time
from pathlib import Path
from typing import Optional, Dict, Any, List

from fastapi import UploadFile
from jose import jwt

from configs import settings
from utils import database as db
from scripts.enhanced_book_analysis import EnhancedBookProcessor



class Helpers:


    def __init__(self) -> None:
        self.ENHANCED_PROCESSOR = EnhancedBookProcessor(use_enhanced_tools=True)
        self._rate: Dict[str, List[float]] = {} 

    # ---------- Rate limit (per-IP dla /preview) ----------
    def _ratelimit_ok(self, ip: str, limit: int = 5, window_s: int = 60) -> bool:
        now = time()
        xs = [t for t in self._rate.get(ip, []) if now - t < window_s]
        if len(xs) >= limit:
            self._rate[ip] = xs
            return False
        xs.append(now)
        self._rate[ip] = xs
        return True

    # ---------- Local FS ----------
    def _save_local(self, file: UploadFile) -> Path:
        Path(settings.STORAGE_DIR).mkdir(parents=True, exist_ok=True)
        suffix = Path(file.filename).suffix or ".pdf"
        safe_name = f"{uuid.uuid4().hex}{suffix}"
        dest = Path(settings.STORAGE_DIR) / safe_name
        with open(dest, "wb") as f:
            shutil.copyfileobj(file.file, f)
        return dest

    @staticmethod
    def _sha256_file(path: Path) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()

    @staticmethod
    def _extract_user_id_from_auth(authorization: Optional[str]) -> Optional[str]:
        if not authorization or not authorization.lower().startswith("bearer "):
            return None
        token = authorization.split(" ", 1)[1].strip()
        try:
            claims = jwt.get_unverified_claims(token)
            return claims.get("sub")
        except Exception:
            return None

    # ---------- Jobs status mapper (pod enum w DB) ----------
    @staticmethod
    def _map_job_status(s: str) -> str:
        s = (s or "").lower()
        return {"running": "processing", "succeeded": "done", "failed": "error"}.get(s, s)

    # ---------- SQLite DB helpers ----------
    def supa_insert_book(
        self,
        user_id: Optional[str],
        title: Optional[str],
        source_sha256: Optional[str],
    ) -> Optional[str]:
        return db.upsert_book(user_id, title, source_sha256)

    def supa_update_book_status(self, book_id: str, status: str) -> None:
        if not book_id:
            return
        db.update_book_status(book_id, status)

    def supa_insert_file(
        self, book_id: str, storage_path: str, pages: int, sha256: Optional[str]
    ) -> Optional[str]:
        return db.insert_file(book_id, storage_path, pages, sha256)

    def supa_job_upsert(
        self,
        job_id: str,
        book_id: str,
        type_: str,
        status: str,
        progress: int,
        message: str,
        error: Optional[str] = None,
    ) -> None:
        db.upsert_job(
            job_id, book_id, type_,
            self._map_job_status(status),
            progress, message, error,
        )

    def supa_insert_summary(self, book_id: str, kind: str, content: Dict[str, Any]) -> None:
        db.insert_summary(book_id, kind, content)

    def supa_insert_chunks(
        self, book_id: str, chunks: List[Dict[str, Any]], batch_size: int = 200
    ) -> None:
        if not chunks:
            return
        db.insert_chunks(book_id, chunks, batch_size)

    def supa_upload_to_storage(self, local_path: Path, storage_bucket: str, storage_key: str) -> str:
        # For local dev, just return the local path — no cloud upload
        return str(local_path)

    # ---------- Background finisher ----------
    def _finish_ingest_after_summary(
        self,
        book_id: Optional[str],
        job_id: str,
        local_path: Path,
        sha: str,
        title: str,
        res: Dict[str, Any],
    ) -> None:
        try:
            storage_path = str(local_path)

            if book_id:
                # files
                self.supa_insert_file(book_id, storage_path, res.get("pages_processed", 0), sha)
                # chunks
                if res.get("chunks"):
                    self.supa_insert_chunks(book_id, res["chunks"])
                # keywords
                if res.get("keywords"):
                    self.supa_insert_summary(
                        book_id,
                        "keywords",
                        {"keywords": [{"token": k, "weight": None} for k in res["keywords"]]},
                    )
                # global/sections summary
                self.supa_insert_summary(
                    book_id,
                    "best_sentences",
                    {
                        "global_summary_text": res.get("summary_text", ""),
                        "section_summaries": res.get("section_summaries", []),
                        "global_summary_sents": res.get("global_summary_sents", []),
                        "sections_analysis": (res.get("document_structure") or {}).get("sections_analysis", {}),
                    },
                )

            # ewaluacja
            evaluation = self.ENHANCED_PROCESSOR.enhanced_evaluation(
                res["summary_text"],
                res["section_summaries"],
                res["chunks"],
                res.get("adaptive_analysis"),
            )

            if book_id:
                self.supa_insert_summary(book_id, "evaluation", evaluation or {})
                self.supa_update_book_status(book_id, "ready")

            self.supa_job_upsert(job_id, book_id or "", "ingest", "succeeded", 100, "done")

        except Exception as e:
            try:
                self.supa_job_upsert(job_id, book_id or "", "ingest", "failed", 100, "error", error=str(e))
                if book_id:
                    self.supa_update_book_status(book_id, "failed")
            except Exception:
                pass
        
