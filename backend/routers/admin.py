"""
Admin API router - Administrative functions
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import List, Dict, Any

from ..database import get_db
from ..auth import get_current_admin_user

router = APIRouter()

class AdminStats(BaseModel):
    """Admin statistics"""
    total_users: int
    total_reports: int
    total_divisions: int
    active_simulations: int
    alerts_sent_today: int

@router.get("/stats", response_model=AdminStats)
async def get_admin_stats(
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Get admin statistics"""

    # Get user count
    users_query = await db.execute("SELECT COUNT(*) as count FROM users")
    total_users = users_query.fetchone().count

    # Get report count
    reports_query = await db.execute("SELECT COUNT(*) as count FROM reports")
    total_reports = reports_query.fetchone().count

    # Get division count
    divisions_query = await db.execute("SELECT COUNT(*) as count FROM ecg_divisions")
    total_divisions = divisions_query.fetchone().count

    # Get active simulations (this would need to be implemented)
    active_simulations = 0  # Placeholder

    # Get alerts sent today
    alerts_query = await db.execute(
        "SELECT COUNT(*) as count FROM alerts WHERE DATE(sent_at) = CURRENT_DATE"
    )
    alerts_sent_today = alerts_query.fetchone().count

    return AdminStats(
        total_users=total_users,
        total_reports=total_reports,
        total_divisions=total_divisions,
        active_simulations=active_simulations,
        alerts_sent_today=alerts_sent_today
    )

@router.post("/reports/{report_id}/moderate")
async def moderate_report(
    report_id: str,
    action: str,  # 'approve', 'reject', 'flag'
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Moderate a user report (admin only)"""

    # This would implement report moderation logic
    # For now, it's a placeholder

    return {"message": f"Report {report_id} moderated with action: {action}"}

@router.get("/audit-log")
async def get_audit_log(
    limit: int = 100,
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Get audit log entries (admin only)"""

    result = await db.execute(
        "SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT :limit",
        {"limit": limit}
    )
    logs = result.fetchall()

    return {"logs": [dict(log) for log in logs]}

# Additional admin functions would be implemented here