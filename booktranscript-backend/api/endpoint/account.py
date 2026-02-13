from fastapi import APIRouter, Depends, HTTPException
from .utils.user import User

router = APIRouter()
user = User()

@router.get("/plan")
def get_acc_plan(user_id: str = Depends(user.require_free)):
    try: 
        plan = user._get_user_plan(user_id)
        return{"plan": plan}
    except Exception:
        return {"plan": "free"}