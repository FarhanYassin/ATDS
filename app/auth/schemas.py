# app/auth/schemas.py
"""
Authentication Schemas
======================
Pydantic schemas untuk request/response validation.
"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class UserCreate(BaseModel):
    """Schema untuk user registration."""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=6, max_length=100)
    full_name: Optional[str] = Field(None, max_length=200)


class UserLogin(BaseModel):
    """Schema untuk user login."""
    email: EmailStr
    password: str


class PasswordReset(BaseModel):
    """Schema untuk password reset."""
    email: EmailStr
    new_password: str = Field(..., min_length=6, max_length=100)


class UserUpdate(BaseModel):
    """Schema untuk update user profile."""
    username: Optional[str] = Field(None, min_length=3, max_length=100)
    full_name: Optional[str] = Field(None, max_length=200)


class UserResponse(BaseModel):
    """Schema untuk user response (tanpa password)."""
    id: int
    email: str
    username: str
    full_name: Optional[str] = None
    is_active: bool
    is_admin: bool
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True  # Allow ORM model conversion


class Token(BaseModel):
    """Schema untuk JWT token response."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class TokenData(BaseModel):
    """Schema untuk decoded token data."""
    user_id: Optional[int] = None
    email: Optional[str] = None
