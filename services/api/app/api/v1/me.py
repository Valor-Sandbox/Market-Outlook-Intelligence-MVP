import uuid

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.security import AnyUser

router = APIRouter(tags=["auth"])


class MeOut(BaseModel):
    id: uuid.UUID
    email: str
    display_name: str
    roles: list[str]


@router.get("/me", response_model=MeOut)
def me(user: AnyUser) -> MeOut:
    return MeOut(id=user.id, email=user.email, display_name=user.display_name, roles=sorted(user.roles))
