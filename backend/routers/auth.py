import os
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from auth import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    ALGORITHM,
    AUTH_COOKIE_NAME,
    COOKIE_DOMAIN,
    COOKIE_SECURE,
    CSRF_COOKIE_NAME,
    CSRF_HEADER_NAME,
    REFRESH_COOKIE_NAME,
    REFRESH_TOKEN_EXPIRE_DAYS,
    SECRET_KEY,
    TOKEN_AUDIENCE,
    TOKEN_ISSUER,
    create_access_token,
    create_refresh_token,
    generate_csrf_token,
    get_current_user,
    hash_password,
    is_token_revoked,
    revoke_token_jti,
    verify_password,
)
from database import get_db
from limiter import limiter
from models import User
from schemas import LanguageUpdate, LoginIn, LoginOut, PseudoUpdate, UserCreate, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])

REGISTER_SECRET = os.getenv("REGISTER_SECRET", "")


def _set_auth_cookies(
    response: Response, access_token: str, refresh_token: str, csrf: str
) -> None:
    common = dict(
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        path="/",
        domain=COOKIE_DOMAIN,
    )
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=access_token,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        **common,
    )
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        **common,
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf,
        httponly=False,  # JS on every app must read it for the double-submit header
        samesite="lax",
        secure=COOKIE_SECURE,
        path="/",
        domain=COOKIE_DOMAIN,
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 86400,
    )


def _clear_auth_cookies(response: Response) -> None:
    for name in (AUTH_COOKIE_NAME, REFRESH_COOKIE_NAME, CSRF_COOKIE_NAME):
        response.delete_cookie(
            key=name,
            samesite="lax",
            secure=COOKIE_SECURE,
            path="/",
            domain=COOKIE_DOMAIN,
        )


@router.post("/register", response_model=UserOut, status_code=201)
@limiter.limit("20/hour")
def register(
    request: Request,
    payload: UserCreate,
    db: Session = Depends(get_db),
    x_register_secret: str = Header(default=""),
):
    if not REGISTER_SECRET or x_register_secret != REGISTER_SECRET:
        raise HTTPException(status_code=403, detail="Forbidden")
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        pseudo=payload.pseudo,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=LoginOut)
@limiter.limit("10/minute")
def login(
    request: Request,
    payload: LoginIn,
    response: Response,
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)
    csrf = generate_csrf_token()
    _set_auth_cookies(response, access_token, refresh_token, csrf)
    return {
        "id": user.id,
        "email": user.email,
        "pseudo": user.pseudo,
        "language": user.language,
    }


@router.post("/refresh", status_code=204)
@limiter.limit("30/minute")
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    """Issue a new access + refresh token pair. Rotates the refresh token."""
    cookie_csrf = request.cookies.get(CSRF_COOKIE_NAME)
    header_csrf = request.headers.get(CSRF_HEADER_NAME)
    if (
        not cookie_csrf
        or not header_csrf
        or not secrets.compare_digest(cookie_csrf, header_csrf)
    ):
        raise HTTPException(status_code=403, detail="CSRF token missing or invalid")
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    if not raw_refresh:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    try:
        payload = jwt.decode(
            raw_refresh,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            audience=TOKEN_AUDIENCE,
            issuer=TOKEN_ISSUER,
        )
        user_id = payload.get("sub")
        jti = payload.get("jti")
        if not user_id or not jti or payload.get("typ") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid credentials")
        if is_token_revoked(db, jti):
            raise HTTPException(status_code=401, detail="Invalid credentials")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Rotate: revoke the old refresh token before issuing a new pair
    revoke_token_jti(db, raw_refresh)
    access_token = create_access_token(user.id)
    new_refresh = create_refresh_token(user.id)
    csrf = generate_csrf_token()
    _set_auth_cookies(response, access_token, new_refresh, csrf)
    return None


@router.get("/me", response_model=LoginOut)
@limiter.limit("60/minute")
def me(request: Request, current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "pseudo": current_user.pseudo,
        "language": current_user.language,
    }


@router.patch("/me", response_model=LoginOut)
@limiter.limit("30/minute")
def update_me(
    request: Request,
    payload: PseudoUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.pseudo = payload.pseudo
    db.commit()
    db.refresh(current_user)
    return {
        "id": current_user.id,
        "email": current_user.email,
        "pseudo": current_user.pseudo,
        "language": current_user.language,
    }


@router.patch("/me/language", response_model=LoginOut)
@limiter.limit("30/minute")
def update_language(
    request: Request,
    payload: LanguageUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.language = payload.language
    db.commit()
    db.refresh(current_user)
    return {
        "id": current_user.id,
        "email": current_user.email,
        "pseudo": current_user.pseudo,
        "language": current_user.language,
    }


@router.post("/logout", status_code=204)
@limiter.limit("20/minute")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    cookie_csrf = request.cookies.get(CSRF_COOKIE_NAME)
    header_csrf = request.headers.get(CSRF_HEADER_NAME)
    if (
        not cookie_csrf
        or not header_csrf
        or not secrets.compare_digest(cookie_csrf, header_csrf)
    ):
        raise HTTPException(status_code=403, detail="CSRF token missing or invalid")
    auth_token = request.cookies.get(AUTH_COOKIE_NAME)
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    if auth_token:
        revoke_token_jti(db, auth_token)
    if raw_refresh:
        revoke_token_jti(db, raw_refresh)
    _clear_auth_cookies(response)
    return None
