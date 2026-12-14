from fastapi import FastAPI, Request, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, selectinload
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy import func, select
from fastapi.staticfiles import StaticFiles
from .routers import posts, users
from .database import get_db
from . import models
from .lifespan import lifespan
from sqlalchemy.ext.asyncio import AsyncSession

# Base.metadata.create_all(bind=engine)

app = FastAPI(lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/media",StaticFiles(directory="media"),name="media")

templates = Jinja2Templates(directory="templates")

app.include_router(posts.router)
app.include_router(users.router)

@app.exception_handler(StarletteHTTPException)
async def custom_http_exception_handler(request: Request, exc: StarletteHTTPException):
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=exc.headers,
        )
    return templates.TemplateResponse(
        request=request,
        name="error.html",
        context={
            "status_code": exc.status_code,
            "message": exc.detail,
        },
        status_code=exc.status_code,
    )

@app.get("/",include_in_schema=False)
async def home(request : Request, db : Session = Depends(get_db)):
    result = await db.execute(
        select(models.Post).options(selectinload(models.Post.author)).order_by(models.Post.date_posted.desc())
        )
    posts = result.scalars().all()
    return templates.TemplateResponse(request, "home.html",{"posts":posts, "title":"Home"})

@app.get("/users/{user_id}/posts", include_in_schema=False, name="user_posts")
async def user_posts_page(user_id : int, request : Request, db : AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not Found")

    result = await db.execute(select(models.Post).options(selectinload(models.Post.author)).where(models.Post.user_id == user_id).order_by(models.Post.date_posted.desc()))
    posts = result.scalars().all()
    return templates.TemplateResponse(
        request,
        "user_posts.html",
        {
            "posts":posts,"user":user,"title":f"{user.username}'s Posts"
        }
    )

@app.get("/posts/{post_id}",include_in_schema=False)
async def get_post(request : Request, post_id : int, db : AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(models.Post).where(models.Post.id == post_id).options(selectinload(models.Post.author))
        )
    post = result.scalars().first()
    if post:
        title = post.title[:50]
        return templates.TemplateResponse(
            request,
            "post.html",
            {"post": post, "title": title},
        )
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Post with Post ID: {post_id} Not Found")

@app.get("/posts/{post_id}/edit", include_in_schema=False)
async def edit_post_page(request: Request, post_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(models.Post)
        .options(selectinload(models.Post.author))
        .where(models.Post.id == post_id)
    )
    post = result.scalars().first()
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Post with ID {post_id} not found"
        )
    return templates.TemplateResponse(
        request,
        "editpost.html",
        {"post": post, "title": "Edit Post"}
    )