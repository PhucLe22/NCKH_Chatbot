from fastapi import APIRouter
from fastapi.responses import JSONResponse
import os

from ..db.chatbotDb import get_connection
from ..constants import StatusCode, Message

router = APIRouter(prefix="/health", tags=["Health"])


def ok(data=None, message=Message.SUCCESS):
    return JSONResponse({"status": StatusCode.OK, "data": data, "message": message})


def err(message: str, status: int = StatusCode.INTERNAL_ERROR):
    return JSONResponse({"status": status, "data": None, "message": message}, status_code=status)


@router.get("/ping", summary="Health check")
def ping():
    return ok({"status": "ok"}, Message.SERVER_ALIVE)


@router.get("/db_check", summary="SQLite connectivity check")
def db_check():
    try:
        conn = get_connection()
        conn.execute("SELECT 1")
        conn.close()
        return ok({"db": "connected"}, Message.DB_CONNECTED)
    except Exception as e:
        return err(f"{Message.ERROR_DB}: {str(e)}")


@router.get("/env", summary="Show selected env vars")
def show_env():
    keys = ["PORT", "DEBUG", "DB_PATH", "DATABASE_URL", "JWT_ACCESS_SECRET", "JWT_REFRESH_SECRET", "GROQ_KEY", "BASE_URL_BE_LOCAL", "BASE_URL_FE_LOCAL"]
    return ok({k: os.getenv(k) for k in keys}, Message.ENV_FETCHED)
