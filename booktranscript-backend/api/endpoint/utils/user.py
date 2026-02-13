from utils import database as db
from configs import settings
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from .helpers import Helpers
from fastapi import HTTPException, Header

PLAN_ORDER = {"free": 0, "premium": 1}

# Dev user for local development (no JWT needed)
DEV_USER_ID = "dev-local-user-0000"

def _ensure_dev_user():
    """Create dev user with premium subscription if not exists."""
    if settings.APP_ENV != "dev":
        return
    sub = db.get_active_subscription(DEV_USER_ID)
    if not sub:
        db.insert_subscription(DEV_USER_ID, plan="premium", expires_at="2099-12-31T23:59:59+00:00")

class User:
    def __init__(self) -> None:
        self._helpers = Helpers()

    def _get_user_plan(self, user_id: str) -> str:
        if not user_id:
            return "free"

        sub = db.get_active_subscription(user_id)
        if not sub:
            return "free"

        plan = (sub.get("plan") or "free").lower()
        exp = sub.get("expires_at")
        if exp:
            try:
                exp_dt = datetime.fromisoformat(exp.replace("Z", "+00:00"))
                if exp_dt < datetime.now(timezone.utc):
                    return "free"
            except Exception:
                pass

        return "premium" if plan == "premium" else "free"

    def _require_plan(self, authorization: Optional[str], min_plan: str = "free") -> str:
        """Zwraca user_id lub podnosi wyjątek gdy brak autoryzacji / plan zbyt niski."""
        # DEV MODE: skip JWT auth, use dev user
        if settings.APP_ENV == "dev":
            _ensure_dev_user()
            return DEV_USER_ID

        user_id = self._helpers._extract_user_id_from_auth(authorization)
        if not user_id:
            raise ValueError("unauthorized")
        user_plan = self._get_user_plan(user_id)
        if PLAN_ORDER[user_plan] < PLAN_ORDER[min_plan]:
            raise PermissionError(f"plan:{user_plan} < required:{min_plan}")
        return user_id

    # ↓↓↓ to są normalne METODY instancji (mają self) i używają self._require_plan ↓↓↓
    def require_premium(self, authorization: Optional[str] = Header(None, alias="Authorization")) -> str:
        try:
            return self._require_plan(authorization, min_plan="premium")
        except ValueError:
            raise HTTPException(status_code=401, detail="unauthorized")
        except PermissionError:
            raise HTTPException(status_code=402, detail="premium_required")

    def require_free(self, authorization: Optional[str] = Header(None, alias="Authorization")) -> str:
        try:
            return self._require_plan(authorization, min_plan="free")
        except ValueError:
            raise HTTPException(status_code=401, detail="unauthorized")

    def log_activity(
        self,
        user_id: Optional[str],
        action: str,
        target: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        status: Optional[str] = "ok",
    ) -> None:
        if not user_id:
            return
        try:
            db.insert_activity(
                user_id=user_id,
                action=action,
                target=target,
                details=details,
                status=status,
            )
        except Exception:
            pass
