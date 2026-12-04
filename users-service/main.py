from fastapi import FastAPI, HTTPException, status
from prometheus_fastapi_instrumentator import Instrumentator

from models.user import UserCreate, UserResponse
from services.user_service import user_service
from models.user import UserLogin, TokenResponse

from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

import time
import logging

from fastapi import Request
from logging_config import setup_logging

from services.token_service import (
    verify_access_token,
    revoke_token
)

from database import engine, Base
import models.user_db

security = HTTPBearer()


app = FastAPI(title="Users Service")

Instrumentator().instrument(app).expose(app)

logger = setup_logging()


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.perf_counter()
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response

    finally:
        duration = round(
            (time.perf_counter() - start_time) * 1000, 2
        )

        if request.url.path != "/metrics":
            level = (
                logging.ERROR if status_code >= 500
                else logging.WARNING if status_code >= 400
                else logging.INFO
            )

            logger.log(
                level,
                "HTTP request processed",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status": status_code,
                    "duration_ms": duration
                }
            )

@app.on_event("startup")
def on_startup():
    try:
        Base.metadata.create_all(bind=engine)
    except Exception:
        pass


@app.get("/")
def home():
    return {"message": "Users Service is running"}


@app.post(
    "/api/v1/auth/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(data: UserCreate):
    try:
        return user_service.register(data)
    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

@app.post(
    "/api/v1/auth/login",
    response_model=TokenResponse
)
def login(data: UserLogin):
    try:
        return user_service.login(data)
    except ValueError as error:
        raise HTTPException(
            status_code=401,
            detail=str(error)
        )

@app.post(
    "/api/v1/auth/logout",
    status_code=status.HTTP_204_NO_CONTENT
)
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token = credentials.credentials

    try:
        verify_access_token(token)
    except ValueError as error:
        raise HTTPException(
            status_code=401,
            detail=str(error)
        )

    revoke_token(token)
    return None