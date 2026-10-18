import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from limiter import limiter
from routers import auth, internal

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)

# Schema is managed by Alembic migrations (run via `alembic upgrade head`
# before the app starts, see Dockerfile / docker-compose.prod.yml).

app = FastAPI(title="Auth Service")

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# CORS is only exercised by the browser's cross-origin refresh call
# (cards.alanbignon.com / alanbignon.com / media.alanbignon.com -> auth.alanbignon.com); same-site
# requests through vps-edge's auth_request never go through CORS at all.
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:4300").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(internal.router)
