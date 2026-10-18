from typing import Literal

from pydantic import BaseModel, ConfigDict


class UserCreate(BaseModel):
    email: str
    password: str
    pseudo: str | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    pseudo: str | None = None
    language: str | None = None


class LoginIn(BaseModel):
    email: str
    password: str


class LoginOut(BaseModel):
    id: int
    email: str
    pseudo: str | None = None
    language: str | None = None


class PseudoUpdate(BaseModel):
    pseudo: str


class LanguageUpdate(BaseModel):
    language: Literal["en", "fr"]
