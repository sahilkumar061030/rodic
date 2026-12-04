from __future__ import annotations

from typing import Any

from pydantic import BaseModel, EmailStr, Field


class ErrorOut(BaseModel):
    code: str
    message: str
    details: Any | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: MeOut


class MeOut(BaseModel):
    id: str
    email: str
    name: str
    role: str
    packages: list[str] = []


TokenOut.model_rebuild()
