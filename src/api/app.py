from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.admin.app import admin
from src.api.routers import router
from src.domain import GoogleAuthError, NonRetryableError, RetryableError
from src.api.lifespan import lifespan

app = FastAPI(lifespan=lifespan)
app.include_router(router)

admin.mount_to(app)


@app.exception_handler(GoogleAuthError)
async def google_auth_error_handler(request: Request, exc: GoogleAuthError):
    return JSONResponse(
        status_code=401,
        content={
            'error': 'google_auth_required',
            'detail': str(exc),
            'auth_url': str(request.url_for('authorize')),
        },
    )


@app.exception_handler(RetryableError)
async def retryable_error_handler(request: Request, exc: RetryableError):
    headers = {'Retry-After': str(int(exc.retry_after))} if exc.retry_after else None
    return JSONResponse(
        status_code=503,
        content={'error': 'service_unavailable', 'detail': str(exc)},
        headers=headers,
    )


@app.exception_handler(NonRetryableError)
async def non_retryable_error_handler(request: Request, exc: NonRetryableError):
    return JSONResponse(
        status_code=502,
        content={'error': 'upstream_error', 'detail': str(exc)},
    )
