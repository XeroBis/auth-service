import os
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import Depends, HTTPException, Request, status
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import get_db
from models import RevokedToken, User

SECRET_KEY = os.environ["SECRET_KEY"]
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
TOKEN_ISSUER = os.getenv("TOKEN_ISSUER", "auth-service")
TOKEN_AUDIENCE = os.getenv("TOKEN_AUDIENCE", "alanbignon.com")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
# Shared across subdomains (cards.alanbignon.com, media.alanbignon.com, alanbignon.com, auth.alanbignon.com)
# so every app on the domain reads the same session cookie. Unset in dev (plain
# localhost has no subdomain to share across), which also means the `__Host-`
# cookie-name prefix (which forbids a Domain attribute) can't be used in prod here.
COOKIE_DOMAIN = os.getenv("COOKIE_DOMAIN") or None
AUTH_COOKIE_NAME = "auth_token"
REFRESH_COOKIE_NAME = "refresh_token"
CSRF_COOKIE_NAME = "csrf_token"
CSRF_HEADER_NAME = "x-csrf-token"

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def _make_token(user_id: int, expire: datetime, typ: str) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "exp": expire,
        "iat": now,
        "nbf": now,
        "iss": TOKEN_ISSUER,
        "aud": TOKEN_AUDIENCE,
        "jti": str(uuid.uuid4()),
        "typ": typ,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def create_access_token(user_id: int) -> str:
    expire = datetime.now(UTC) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return _make_token(user_id, expire, "access")


def create_refresh_token(user_id: int) -> str:
    expire = datetime.now(UTC) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    return _make_token(user_id, expire, "refresh")


def revoke_token_jti(db: Session, token: str) -> None:
    """Decode a JWT (ignoring expiry/aud) and add its jti to the denylist."""
    payload = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        options={"verify_exp": False, "verify_aud": False},
    )
    jti = payload.get("jti")
    exp = payload.get("exp")
    if not jti or not exp:
        raise ValueError("Token missing jti or exp claim; revocation impossible")
    expires_at = datetime.fromtimestamp(exp, tz=UTC)
    try:
        db.add(RevokedToken(jti=jti, expires_at=expires_at))
        db.commit()
    except IntegrityError:
        db.rollback()  # jti already in denylist — idempotent
    except Exception:
        db.rollback()
        raise


def is_token_revoked(db: Session, jti: str) -> bool:
    return db.query(RevokedToken).filter(RevokedToken.jti == jti).first() is not None


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def _decode_access_token(db: Session, token: str) -> User:
    exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            audience=TOKEN_AUDIENCE,
            issuer=TOKEN_ISSUER,
        )
        user_id = payload.get("sub")
        jti = payload.get("jti")
        if user_id is None or jti is None or payload.get("typ") != "access":
            raise exc
        if is_token_revoked(db, jti):
            raise exc
    except JWTError:
        raise exc
    user = db.query(User).filter(User.id == int(user_id)).first()
    if user is None:
        raise exc
    return user


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    auth_token = request.cookies.get(AUTH_COOKIE_NAME)
    if not auth_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = _decode_access_token(db, auth_token)
    # CSRF: double-submit cookie check for state-changing requests
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        cookie_csrf = request.cookies.get(CSRF_COOKIE_NAME)
        header_csrf = request.headers.get(CSRF_HEADER_NAME)
        if (
            not cookie_csrf
            or not header_csrf
            or not secrets.compare_digest(cookie_csrf, header_csrf)
        ):
            raise HTTPException(status_code=403, detail="CSRF token missing or invalid")
    return user
