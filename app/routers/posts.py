from fastapi import FastAPI, Response, status, HTTPException, Depends, APIRouter, Request
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import func, select
from typing import List
from .. import models
from ..lifespan import lifespan
from ..database import get_db
from fastapi.templating import Jinja2Templates
from typing import Optional, List
from starlette.exceptions import HTTPException as StarletteHTTPException
from ..auth import CurrentUser
from ..schemas import postCreate, PostBase, PostResponse, PostUpdate
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(
    prefix="/api/posts",
    tags=["Posts"],
    lifespan=lifespan
)

templates = Jinja2Templates(directory="templates")

@router.get("/",response_model=list[PostResponse])
async def get_posts(db : AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Post).options(selectinload(models.Post.author)).order_by(models.Post.date_posted.desc()))
    posts = result.scalars().all()
    return posts

@router.post("/", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    post: postCreate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    new_post = models.Post(
        title=post.title,
        content=post.content,
        user_id=current_user.id,
    )

    db.add(new_post)
    await db.commit()
    await db.refresh(new_post, attribute_names=["author"])
    return new_post


@router.get("/{post_id}", response_model=PostResponse)
async def get_post(post_id : int, db : AsyncSession = Depends(get_db)):

    result = await db.execute(select(models.Post).options(selectinload(models.Post.author)).where(models.Post.id == post_id))
    post = result.scalars().first()

    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post Not Found")
    return post


@router.patch("/{post_id}/update", response_model=PostResponse)
async def update_post(
    post_id: int,
    updated_post: PostUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalars().first()

    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")

    if post.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this post",
        )

    if updated_post.title is not None:
        post.title = updated_post.title
    if updated_post.content is not None:
        post.content = updated_post.content

    await db.commit()
    await db.refresh(post, attribute_names=["author"])
    return post


@router.delete("/{post_id}/delete", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: int,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalars().first()

    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    if post.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this post",
        )

    await db.delete(post)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)