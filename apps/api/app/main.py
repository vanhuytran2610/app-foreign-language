import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.routers import admin, auth, learn, me, speech, system
from app.services import generation  # noqa: F401  (đăng ký handler việc nền)

logging.basicConfig(level=logging.INFO)

UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(title="Havoy API", version="0.1.0", docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip().rstrip("/") for o in s.cors_origins.split(",") if o.strip()],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def csrf_guard(request: Request, call_next):
        """Cookie SameSite=Lax + bắt buộc header X-Requested-With cho request ghi (form HTML không gửi được header này).
        Bỏ qua cron và QStash (đã xác thực bằng chữ ký/secret)."""
        path = request.url.path
        if request.method in UNSAFE and not path.startswith(("/api/jobs/", "/api/cron/")) and request.headers.get("x-requested-with") != "XMLHttpRequest":
            return JSONResponse({"detail": "Thiếu header X-Requested-With"}, status_code=403)
        return await call_next(request)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        errors = [{"field": ".".join(str(x) for x in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()]
        return JSONResponse({"detail": "Dữ liệu không hợp lệ", "errors": errors}, status_code=422)

    for r in (auth.router, learn.router, speech.router, me.router, admin.router, system.router):
        app.include_router(r, prefix="/api")

    @app.get("/api/health")
    async def health():
        return {"ok": True}

    return app


app = create_app()
