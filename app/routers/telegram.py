from fastapi import APIRouter
from pydantic import BaseModel
from typing import Dict, Any
from datetime import datetime

from app.alerting.telegram import telegram_alerter

router = APIRouter(prefix="/api/telegram", tags=["Telegram"])

class TestMessage(BaseModel):
    message: str = "This is a test message from your API Threat Detection System."

@router.get("/status")
async def get_telegram_status():
    """Check Telegram connection status."""
    return await telegram_alerter.check_connection()

@router.post("/test")
async def send_test_message(payload: TestMessage):
    """Send a test message to the configured alerting channel."""
    result = await telegram_alerter.send_alert(
        ip_address="127.0.0.1",
        endpoint="/test/connection",
        threat_type="TEST_ALERT",
        anomaly_score=-0.9,
        timestamp=datetime.now().isoformat(),
        additional_info={"note": payload.message}
    )
    return result
