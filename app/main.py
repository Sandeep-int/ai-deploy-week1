# app/main.py
import os
import logging
from logging.handlers import RotatingFileHandler
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.models import TextIn
from app.utils import hf_predict

  

# load .env from project root
load_dotenv()

APP_NAME = os.getenv("APP_NAME", "week1-fastapi")
PORT = int(os.getenv("PORT", "8000"))
LOG_FILE = os.getenv("LOG_FILE", "/app/logs/app.log")

# ---------- logging (console + rotating file) ----------
logger = logging.getLogger(APP_NAME)
logger.setLevel(logging.INFO)
fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")

# console handler
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(fmt)
    logger.addHandler(ch)

    # rotating file handler (create folder if needed)
    try:
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        fh = RotatingFileHandler(LOG_FILE, maxBytes=5_000_000, backupCount=2, encoding="utf-8")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    except Exception as e:
        # if logging to file fails (e.g. during local dev without proper permissions),
        # we still continue with console logging, but log the problem.
        logger.warning("Could not setup file logging: %s", e)

# ---------- FastAPI app ----------
app = FastAPI(title=APP_NAME)

# ---------- CORS middleware ----------
# During development you can set allow_origins=["*"], but it's safer to list origins explicitly.
origins = [
    "http://127.0.0.1:5500",               # Live Server local dev
    "http://localhost:5500",               # alternate local host
    "http://localhost:8000",               # local backend
    "http://127.0.0.1:8000",               # local backend IP
    "https://ai-deploy-week1.onrender.com" # your deployed backend
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    logger.info("Starting application (env=%s)", os.getenv("APP_ENV"))


@app.get("/")
def root() -> Dict[str, str]:
    return {"message": f"{APP_NAME} is running"}


@app.post("/predict")
def predict(payload: TextIn) -> Dict[str, Any]:
    text = payload.text
    if not text or not text.strip():
        # use HTTPException for client errors (4xx)
        raise HTTPException(status_code=400, detail="text is required")
    logger.info("Received text length=%d", len(text))
    try:
        result = hf_predict(text)
    except Exception as e:
        logger.exception("Model error: %s", e)
        raise HTTPException(status_code=500, detail="Model error")
    return {"input": text, "prediction": result}


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


# ---------- Error handlers (structured JSON responses) ----------

def format_error_response(status_code: int, message: str, details: Any = None) -> JSONResponse:
    payload = {"status": status_code, "message": message}
    if details is not None:
        payload["details"] = details
    return JSONResponse(status_code=status_code, content=payload)


# Validation errors from request body / query params
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # exc.errors() contains list of validation problems
    logger.warning("Validation error for request %s : %s", request.url.path, exc.errors())
    return format_error_response(
        status_code=422,
        message="Request validation failed",
        details=exc.errors(),
    )


# HTTPExceptions raised manually (e.g. HTTPException(400, ...))
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    logger.info("HTTPException for %s: %s", request.url.path, exc.detail)
    return format_error_response(status_code=exc.status_code, message=str(exc.detail))


# Catch-all for any unexpected exception (500)
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    # Log full stack trace on server side for debugging
    logger.exception("Unhandled error on %s: %s", request.url.path, exc)
    # Return safe message to client
    return format_error_response(
        status_code=500, message="Internal server error"
    )
