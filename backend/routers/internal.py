import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from auth import AUTH_COOKIE_NAME, CSRF_COOKIE_NAME, CSRF_HEADER_NAME, _decode_access_token
from database import get_db

router = APIRouter(prefix="/internal", tags=["internal"])

# Methods vps-edge's `auth_request` subrequest is always GET, so the app's
# original method is forwarded separately as X-Original-Method (see
# vps-edge/nginx.conf) — needed here to know whether the CSRF double-submit
# check applies, same rule every app's own get_current_user used to apply
# before auth moved behind the edge.
_SAFE_METHODS = ("GET", "HEAD", "OPTIONS")


@router.get("/validate", status_code=204)
def validate(request: Request, response: Response, db: Session = Depends(get_db)):
    """Target of vps-edge's `auth_request` directive.

    204 + X-User-Id/X-User-Email/X-User-Pseudo/X-User-Language headers on a
    valid session, which nginx copies onto the real upstream request via
    `auth_request_set`; 401 otherwise, which nginx turns into a redirect to
    the login page.
    """
    auth_token = request.cookies.get(AUTH_COOKIE_NAME)
    if not auth_token:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    user = _decode_access_token(db, auth_token)

    original_method = request.headers.get("x-original-method", "GET").upper()
    if original_method not in _SAFE_METHODS:
        cookie_csrf = request.cookies.get(CSRF_COOKIE_NAME)
        header_csrf = request.headers.get(CSRF_HEADER_NAME)
        if (
            not cookie_csrf
            or not header_csrf
            or not secrets.compare_digest(cookie_csrf, header_csrf)
        ):
            raise HTTPException(status_code=403, detail="CSRF token missing or invalid")

    response.headers["X-User-Id"] = str(user.id)
    response.headers["X-User-Email"] = user.email
    response.headers["X-User-Pseudo"] = user.pseudo or ""
    response.headers["X-User-Language"] = user.language or "fr"
