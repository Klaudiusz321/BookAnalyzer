from fastapi import APIRouter
from configs import settings

router = APIRouter()

@router.get("/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV, "enhanced_only": True}
