import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.chat import router as chat_router
from app.core.config import settings
from app.repositories.chat_repository import get_chat_repository
from app.repositories.recommendation_repository import get_recommendation_repository


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)


app = FastAPI(title="Course Recommender Assistant")
app.include_router(chat_router)


@app.on_event("startup")
def warmup_repositories() -> None:
    get_recommendation_repository()
    get_chat_repository()


@app.exception_handler(RequestValidationError)
def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": exc.errors()})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
