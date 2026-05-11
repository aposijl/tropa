from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from api.deps import get_current_user
from models.base import get_db
from models.comment import Comment
from models.user import User

router = APIRouter()


class CommentCreate(BaseModel):
    text: str


class CommentOut(BaseModel):
    id: UUID
    route_id: UUID
    user_id: UUID
    email: str
    text: str
    created_at: datetime


@router.get("/{route_id}", response_model=list[CommentOut])
def list_comments(route_id: UUID, db: Session = Depends(get_db)):
    rows = (
        db.query(Comment)
        .options(joinedload(Comment.user))
        .filter(Comment.route_id == route_id)
        .order_by(Comment.created_at)
        .all()
    )
    return [
        CommentOut(
            id=c.id,
            route_id=c.route_id,
            user_id=c.user_id,
            email=c.user.email,
            text=c.text,
            created_at=c.created_at,
        )
        for c in rows
    ]


@router.post("/{route_id}", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def add_comment(
    route_id: UUID,
    body: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not body.text.strip():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Comment cannot be empty.")

    comment = Comment(
        route_id=route_id,
        user_id=current_user.id,
        text=body.text.strip(),
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)

    return CommentOut(
        id=comment.id,
        route_id=comment.route_id,
        user_id=comment.user_id,
        email=current_user.email,
        text=comment.text,
        created_at=comment.created_at,
    )
