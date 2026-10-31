from typing import Optional
from fastapi import APIRouter, Header, HTTPException, status
from app.core.config import settings
from app.services.cron_service import execute_db_ping

router = APIRouter(prefix="/cron", tags=["cron"])


@router.get("/db-ping")
@router.post("/db-ping")
async def trigger_db_ping(
    x_cron_key: Optional[str] = Header(None, alias="X-Cron-Key"),
    authorization: Optional[str] = Header(None),
):
    """
    Trigger a daily keep-alive database ping.
    Secured with CRON_SECRET when configured in production.
    """
    expected_secret = settings.CRON_SECRET

    if expected_secret:
        token = None
        if authorization and authorization.lower().startswith("bearer "):
            token = authorization[7:].strip()
        elif x_cron_key:
            token = x_cron_key.strip()

        if token != expected_secret:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing cron authentication key",
            )

    result = execute_db_ping()
    if result.get("status") != "healthy":
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result,
        )

    return {
        "success": True,
        "message": "Database keep-alive hit executed successfully",
        "result": result,
    }

