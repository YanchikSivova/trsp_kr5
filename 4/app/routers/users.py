from fastapi import APIRouter, Depends

from app.dependencies import get_current_user
from app.schemas import User

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=User)
def me(user: dict = Depends(get_current_user)):
    return user


@router.get("/{user_id}", response_model=User)
def get_user(user_id: int):
    return {"id": user_id, "role": "user"}

