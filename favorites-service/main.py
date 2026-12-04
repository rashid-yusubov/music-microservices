from uuid import UUID

from fastapi import FastAPI, Depends, HTTPException, status
from prometheus_fastapi_instrumentator import Instrumentator

from security.auth import get_current_user
from services.favorite_service import favorite_service
from clients.external_client import ExternalServiceError

import time
import logging

from fastapi import Request
from logging_config import setup_logging


app = FastAPI(title="Favorites Service")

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

@app.put(
    "/api/v1/favorites/tracks/{track_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def add_track(
    track_id: UUID,
    user_id: UUID = Depends(get_current_user)
):
    try:
        favorite_service.add_track(user_id, track_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except ExternalServiceError as error:
        raise HTTPException(status_code=503, detail=str(error))


@app.delete(
    "/api/v1/favorites/tracks/{track_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def remove_track(
    track_id: UUID,
    user_id: UUID = Depends(get_current_user)
):
    favorite_service.remove_track(user_id, track_id)


@app.put(
    "/api/v1/favorites/playlists/{playlist_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def add_playlist(
    playlist_id: UUID,
    user_id: UUID = Depends(get_current_user)
):
    try:
        favorite_service.add_playlist(user_id, playlist_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except ExternalServiceError as error:
        raise HTTPException(status_code=503, detail=str(error))


@app.delete(
    "/api/v1/favorites/playlists/{playlist_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def remove_playlist(
    playlist_id: UUID,
    user_id: UUID = Depends(get_current_user)
):
    favorite_service.remove_playlist(user_id, playlist_id)