from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.core.phone import validate_phone


class OtpSendRequest(BaseModel):
    phone: str

    def model_post_init(self, __context) -> None:
        self.phone = validate_phone(self.phone)


class OtpSendResponse(BaseModel):
    success: bool = True
    expires_in: int = 60


class OtpVerifyRequest(BaseModel):
    phone: str
    otp: str

    def model_post_init(self, __context) -> None:
        self.phone = validate_phone(self.phone)
        self.otp = self.otp.strip()
        if not (self.otp.isdigit() and len(self.otp) == 6):
            raise ValueError("otp must be 6 digits")


class UserPublic(BaseModel):
    id: UUID
    phone: str
    role: str


class OtpVerifyResponse(BaseModel):
    access_token: str
    refresh_token: str
    user: UserPublic


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., min_length=1)


class LogoutRequest(BaseModel):
    refresh_token: str = Field(..., min_length=1)


class UsersMeResponse(BaseModel):
    id: UUID
    phone: str
    email: EmailStr | None
    name: str | None
    role: str
    created_at: datetime


class UsersMePatchRequest(BaseModel):
    name: str | None = Field(default=None, max_length=200)
    email: EmailStr | None = Field(default=None)

