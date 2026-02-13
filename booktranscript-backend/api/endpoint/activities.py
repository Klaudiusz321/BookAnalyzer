from fastapi import APIRouter, HTTPException, Depends
from configs import settings
from api.endpoint.utils.helpers import Helpers
from api.endpoint.utils.user import User
from utils import database as db

router = APIRouter()
helpers = Helpers()
user = User()



@router.get("/activities")
async def get_user_activities(
    limit: int = 20,
    offset: int = 0,
    user_id: str = Depends(user.require_free)
):
    """Get user's activity history for timeline display"""
    
    try:
        activities = db.list_activities(user_id, limit=limit, offset=offset)
        
        # Enrich with book titles if needed
        for activity in activities:
            if activity.get("target") and activity.get("action", "").startswith("book_"):
                try:
                    book = db.get_book(activity["target"])
                    if book:
                        activity["book_title"] = book.get("title")
                except Exception:
                    pass
        
        return {
            "activities": activities,
            "count": len(activities),
            "limit": limit,
            "offset": offset
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch activities: {str(e)}")