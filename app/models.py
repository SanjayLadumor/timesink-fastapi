from __future__ import annotations
from .database import Base
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Text, DateTime
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.sql.sqltypes import TIMESTAMP
from sqlalchemy.sql.expression import text
from datetime import datetime, UTC

class User(Base):
    __tablename__ = "users"

    id : Mapped[int] = mapped_column(Integer,primary_key=True,nullable=False)
    username : Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email : Mapped[str] = mapped_column(String(120),nullable=False,unique=True)
    password_hashed : Mapped[str] = mapped_column(String(200),nullable=False)
    image_file : Mapped[str | None] = mapped_column(Text, nullable=True, default=None)

    posts : Mapped[list[Post]] = relationship(back_populates="author", cascade="all, delete-orphan")

    @property
    def image_path(self) -> str:
        if self.image_file:
            if self.image_file.startswith(("http://", "https://", "data:")):
                return self.image_file
            return f"/media/profile_pics/{self.image_file}"
        return "/static/profile_pics/default.jpg"

class Post(Base):
    __tablename__ = "posts"

    id : Mapped[int] = mapped_column(Integer,primary_key=True,nullable=False)
    title: Mapped[str] = mapped_column(String,nullable=False)
    content: Mapped[str] = mapped_column(Text,nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id",ondelete="CASCADE"), nullable=False, index=True)
    date_posted: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True),nullable=False,server_default=text('now()'))

    author: Mapped[User] = relationship(back_populates="posts")