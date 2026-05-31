"""
Status API router - Get current power status for divisions
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

from ..database import get_db
from ..core import aggregator

router = APIRouter()

class DivisionStatusResponse(BaseModel):
    """Division status response"""
    division_id: str = Field(..., description="Division ID")
    name: str = Field(..., description="Division name")
    region: str = Field(..., description="Region name")
    status: str = Field(..., description="Current status")
    confidence: float = Field(..., description="Confidence level")
    report_count: int = Field(..., description="Number of reports")
    last_report_at: Optional[datetime] = Field(None, description="Last report timestamp")
    outage_started_at: Optional[datetime] = Field(None, description="Outage start time")
    outage_duration_minutes: Optional[int] = Field(None, description="Outage duration")
    center_lat: float = Field(..., description="Center latitude")
    center_lng: float = Field(..., description="Center longitude")

class StatusSummaryResponse(BaseModel):
    """Status summary response"""
    total_divisions: int = Field(..., description="Total divisions")
    divisions_with_power: int = Field(..., description="Divisions with power")
    divisions_without_power: int = Field(..., description="Divisions without power")
    divisions_mixed: int = Field(..., description="Divisions with mixed status")
    divisions_unknown: int = Field(..., description="Divisions with unknown status")
    total_reports_today: int = Field(..., description="Reports today")
    last_updated: datetime = Field(..., description="Last update time")

@router.get("/status", response_model=List[DivisionStatusResponse])
async def get_all_division_status(db: AsyncSession = Depends(get_db)):
    """Get current status for all divisions"""

    query = await db.execute(
        """
        SELECT
            ds.*,
            ed.name,
            ed.region,
            ed.center_lat,
            ed.center_lng
        FROM division_status ds
        JOIN ecg_divisions ed ON ds.division_id = ed.id
        ORDER BY ed.name
        """
    )
    results = query.fetchall()

    return [
        DivisionStatusResponse(
            division_id=r.division_id,
            name=r.name,
            region=r.region,
            status=r.status,
            confidence=r.confidence,
            report_count=r.report_count,
            last_report_at=r.last_report_at,
            outage_started_at=r.outage_started_at,
            outage_duration_minutes=r.outage_duration_minutes,
            center_lat=r.center_lat,
            center_lng=r.center_lng
        )
        for r in results
    ]

@router.get("/status/{division_id}", response_model=DivisionStatusResponse)
async def get_division_status(
    division_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get current status for a specific division"""

    # Check if division exists
    division_query = await db.execute(
        "SELECT * FROM ecg_divisions WHERE id = :division_id",
        {"division_id": division_id}
    )
    division = division_query.fetchone()
    if not division:
        raise HTTPException(status_code=404, detail="Division not found")

    # Get status
    status_query = await db.execute(
        "SELECT * FROM division_status WHERE division_id = :division_id",
        {"division_id": division_id}
    )
    status = status_query.fetchone()

    if not status:
        # No status yet, return default
        return DivisionStatusResponse(
            division_id=division_id,
            name=division.name,
            region=division.region,
            status="unknown",
            confidence=0.0,
            report_count=0,
            last_report_at=None,
            outage_started_at=None,
            outage_duration_minutes=None,
            center_lat=division.center_lat,
            center_lng=division.center_lng
        )

    return DivisionStatusResponse(
        division_id=status.division_id,
        name=division.name,
        region=division.region,
        status=status.status,
        confidence=status.confidence,
        report_count=status.report_count,
        last_report_at=status.last_report_at,
        outage_started_at=status.outage_started_at,
        outage_duration_minutes=status.outage_duration_minutes,
        center_lat=division.center_lat,
        center_lng=division.center_lng
    )

@router.post("/status/{division_id}/refresh")
async def refresh_division_status(
    division_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Manually refresh status for a division"""

    # Check if division exists
    division_query = await db.execute(
        "SELECT id FROM ecg_divisions WHERE id = :division_id",
        {"division_id": division_id}
    )
    division = division_query.fetchone()
    if not division:
        raise HTTPException(status_code=404, detail="Division not found")

    # Refresh status
    status_data = await aggregator.update_division_status(db, division_id)

    return {"message": f"Status refreshed for division {division_id}", "status": status_data}

@router.get("/status/summary", response_model=StatusSummaryResponse)
async def get_status_summary(db: AsyncSession = Depends(get_db)):
    """Get system-wide status summary"""

    # Get division counts by status
    status_counts_query = await db.execute(
        """
        SELECT status, COUNT(*) as count
        FROM division_status
        GROUP BY status
        """
    )
    status_counts = {row.status: row.count for row in status_counts_query.fetchall()}

    # Get total divisions
    total_divisions_query = await db.execute("SELECT COUNT(*) as count FROM ecg_divisions")
    total_divisions = total_divisions_query.fetchone().count

    # Get today's reports
    today_reports_query = await db.execute(
        """
        SELECT COUNT(*) as count FROM reports
        WHERE DATE(created_at) = CURRENT_DATE
        """
    )
    today_reports = today_reports_query.fetchone().count

    # Get last update time
    last_update_query = await db.execute(
        "SELECT MAX(created_at) as last_updated FROM division_status"
    )
    last_update = last_update_query.fetchone().last_updated or datetime.utcnow()

    return StatusSummaryResponse(
        total_divisions=total_divisions,
        divisions_with_power=status_counts.get('on', 0),
        divisions_without_power=status_counts.get('off', 0),
        divisions_mixed=status_counts.get('mixed', 0),
        divisions_unknown=status_counts.get('unknown', 0),
        total_reports_today=today_reports,
        last_updated=last_update
    )