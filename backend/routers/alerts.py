"""
Alerts API router - Manage alert notifications
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import List

from ..database import get_db
from ..auth import get_current_admin_user

router = APIRouter()

class AlertResponse(BaseModel):
    """Alert response"""
    id: str
    subscription_id: str
    alert_type: str
    channel: str
    message: str
    sent_at: str
    delivery_status: str

@router.get("/alerts", response_model=List[AlertResponse])
async def get_alerts(
    limit: int = 100,
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Get recent alerts (admin only)"""

    result = await db.execute(
        "SELECT * FROM alerts ORDER BY sent_at DESC LIMIT :limit",
        {"limit": limit}
    )
    alerts = result.fetchall()

    return [
        AlertResponse(
            id=str(a.id),
            subscription_id=str(a.subscription_id),
            alert_type=a.alert_type,
            channel=a.channel,
            message=a.message,
            sent_at=a.sent_at.isoformat(),
            delivery_status=a.delivery_status
        )
        for a in alerts
    ]

# Alert sending functionality would be implemented here
# For now, this is a placeholder for the alert system