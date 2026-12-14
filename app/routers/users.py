import base64
from io import BytesIO
from fastapi import status, HTTPException, Depends, APIRouter, Request, Response, File, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select
from .. import models
from ..lifespan import lifespan
from ..database import get_db
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException
from ..schemas import postCreate, PostBase, PostResponse, PostUpdate, UserPublic, userPrivate, UserBase, UserCreate, UserUpdate, Token
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import UTC, datetime, timedelta, timezone
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func
from ..auth import CurrentUser, create_access_token, hash_password, verify_password
from ..config import settings
from typing import Annotated


router = APIRouter(
    prefix="/api/users",
    tags=["Users"],
    lifespan=lifespan
)

templates = Jinja2Templates(directory="templates")

@router.post("/",response_model=userPrivate,status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate, db : AsyncSession = Depends(get_db)):

    result = await db.execute(select(models.User).where(func.lower(models.User.username) == user.username.lower()))
    existing_user = result.scalars().first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username Already Exists"
        )
    
    result = await db.execute(select(models.User).where(func.lower(models.User.email) == user.email.lower()))
    existing_email = result.scalars().first()

    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email Already Exists"
        )

    new_user = models.User(
        username=user.username,
        email=user.email.lower(),
        password_hashed=hash_password(user.password)
    )

    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    return new_user


@router.post("/token", response_model=Token)
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(models.User).where(
            func.lower(models.User.email) == form_data.username.lower(),
        ),
    )
    user = result.scalars().first()
    if not user or not verify_password(form_data.password, user.password_hashed):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": str(user.id)},
        expires_delta=access_token_expires,
    )
    return Token(access_token=access_token, token_type="bearer")


@router.get("/me", response_model=userPrivate)
async def get_current_user(current_user: CurrentUser):
    """Get the currently authenticated user."""
    return current_user


MAX_PROFILE_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}


def _process_profile_image(contents: bytes) -> str:
    """Validate, orient, center-crop, and encode a profile picture as a compact JPEG data URL."""
    try:
        with Image.open(BytesIO(contents)) as raw_img:
            oriented = ImageOps.exif_transpose(raw_img)
            if oriented.mode in ("RGBA", "LA") or (
                oriented.mode == "P" and "transparency" in oriented.info
            ):
                rgba = oriented.convert("RGBA")
                background = Image.new("RGB", rgba.size, (255, 255, 255))
                background.paste(rgba, mask=rgba.split()[3])
                rgb_img = background
            else:
                rgb_img = oriented.convert("RGB")

            cropped = ImageOps.fit(rgb_img, (256, 256), method=Image.Resampling.LANCZOS)
            out_buf = BytesIO()
            cropped.save(out_buf, format="JPEG", quality=82, optimize=True)
    except (UnidentifiedImageError, OSError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image file.",
        )

    encoded = base64.b64encode(out_buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


@router.post("/me/picture", response_model=userPrivate)
async def upload_profile_picture(
    current_user: CurrentUser,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Upload and update the authenticated user's profile picture."""
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only JPEG, PNG, and WebP images are allowed.",
        )

    contents = await file.read()
    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(contents) > MAX_PROFILE_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image must be smaller than 5 MB.",
        )

    current_user.image_file = _process_profile_image(contents)
    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.delete("/me/picture", response_model=userPrivate)
async def remove_profile_picture(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    """Reset the authenticated user's profile picture to the default image."""
    current_user.image_file = None
    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.get("/{user_id}", response_model=UserPublic)
async def get_user(user_id : int, request : Request, db : AsyncSession = Depends(get_db)):

    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User with ID: {user_id} not Found")
    return user


@router.get("/{user_id}/posts", response_model=list[PostResponse])
async def get_user_posts(user_id: int, db : AsyncSession = Depends(get_db)):

    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User with ID: {user_id} not Found")

    result = await db.execute(select(models.Post).options(selectinload(models.Post.author)).where(models.Post.user_id == user_id).order_by(models.Post.date_posted.desc()))
    posts = result.scalars().all()
    return posts

@router.patch("/{user_id}/edit", response_model=userPrivate)
async def update_user(
    request: Request,
    user_id: int,
    updated_user: UserUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this user",
        )

    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()
    
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    if updated_user.username is not None and updated_user.username.lower() != user.username.lower():
        result = await db.execute(select(models.User).where(func.lower(models.User.username) == updated_user.username.lower()))
        existing_username = result.scalars().first()
        if existing_username:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username Already Exists")
        
    if updated_user.email is not None and updated_user.email.lower() != user.email.lower():
        result = await db.execute(select(models.User).where(func.lower(models.User.email) == updated_user.email.lower()))
        existing_email = result.scalars().first()
        if existing_email:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email Already Exists")

    if updated_user.username is not None:
        user.username = updated_user.username
    if updated_user.email is not None:
        user.email = updated_user.email.lower()
    if updated_user.image_file is not None:
        user.image_file = updated_user.image_file
    
    await db.commit()
    await db.refresh(user)
    return user

    # return templates.TemplateResponse(request,"editpost.html",{"post":post})

@router.delete("/{user_id}/delete", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this user",
        )

    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    await db.delete(user)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
