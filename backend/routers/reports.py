"""
Reports API router - Handle power outage/restoration reports
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid

from ..database import get_db
from ..models import Report, User, ECGDivision
from ..auth import get_current_user
from ..core import aggregator
from ..config import settings

router = APIRouter()

class ReportCreate(BaseModel):
    """Report creation request"""
    division_id: str = Field(..., description="ECG division ID")
    status_type: str = Field(..., description="Status type: 'off' or 'on'")
    latitude: float = Field(..., ge=-90, le=90, description="GPS latitude")
    longitude: float = Field(..., ge=-180, le=180, description="GPS longitude")
    accuracy: Optional[float] = Field(None, description="GPS accuracy in meters")
    notes: Optional[str] = Field(None, max_length=500, description="Optional notes")
    anonymous: bool = Field(True, description="Submit anonymously")

    class Config:
        schema_extra = {
            "example": {
                "division_id": "ACC-01",
                "status_type": "off",
                "latitude": 5.6037,
                "longitude": -0.1870,
                "accuracy": 10.0,
                "notes": "Power went out suddenly",
                "anonymous": True
            }
        }

class ReportResponse(BaseModel):
    """Report response"""
    id: str
    division_id: str
    status_type: str
    latitude: float
    longitude: float
    notes: Optional[str]
    source_type: str
    trust_weight: float
    created_at: datetime

@router.post("/reports", response_model=ReportResponse)
def submit_report(
    report_data: ReportCreate,
    background_tasks: BackgroundTasks,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Submit a power outage or restoration report"""

    # Validate status type
    if report_data.status_type not in ['off', 'on']:
        raise HTTPException(status_code=400, detail="Status type must be 'off' or 'on'")

    # Check if division exists
    division = db.query(ECGDivision).filter(ECGDivision.id == report_data.division_id).first()
    if not division:
        raise HTTPException(status_code=404, detail="Division not found")

    # Rate limiting check (simplified - in production use Redis)
    user_id = str(current_user.id) if current_user else None
    if user_id:
        # Check recent reports from this user (simplified for SQLite)
        from datetime import datetime, timedelta
        window_start = datetime.utcnow() - timedelta(seconds=settings.rate_limit_window_seconds)
        recent_count = db.query(Report).filter(
            Report.user_id == user_id,
            Report.created_at > window_start
        ).count()

        if recent_count >= settings.rate_limit_requests:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Maximum {settings.rate_limit_requests} reports per {settings.rate_limit_window_seconds} seconds"
            )

    # Determine trust weight
    trust_weight = 1.0
    if current_user:
        trust_weight = current_user.reputation_score
    elif not report_data.anonymous:
        # Anonymous reports get lower trust
        trust_weight = 0.7

    # Create report
    report_id = str(uuid.uuid4())
    report = Report(
        id=report_id,
        user_id=current_user.id if current_user and not report_data.anonymous else None,
        division_id=report_data.division_id,
        status_type=report_data.status_type,
        latitude=report_data.latitude,
        longitude=report_data.longitude,
        accuracy=report_data.accuracy,
        notes=report_data.notes,
        source_type="user",
        trust_weight=trust_weight,
        is_verified=False
    )

    # Save to database
    db.add(report)
    db.commit()
    db.refresh(report)

    # Process report in background
    background_tasks.add_task(aggregator.process_new_report, db, report)

    return ReportResponse(
        id=str(report.id),
        division_id=report.division_id,
        status_type=report.status_type,
        latitude=report.latitude,
        longitude=report.longitude,
        notes=report.notes,
        source_type=report.source_type,
        trust_weight=report.trust_weight,
        created_at=report.created_at
    )

@router.get("/reports", response_model=List[ReportResponse])
def get_reports(
    division_id: Optional[str] = None,
    status_type: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """Get reports with optional filtering"""

    query = db.query(Report)

    if division_id:
        query = query.filter(Report.division_id == division_id)

    if status_type:
        query = query.filter(Report.status_type == status_type)

    reports = query.order_by(Report.created_at.desc()).limit(limit).offset(offset).all()

    return [
        ReportResponse(
            id=str(r.id),
            division_id=r.division_id,
            status_type=r.status_type,
            latitude=r.latitude,
            longitude=r.longitude,
            notes=r.notes,
            source_type=r.source_type,
            trust_weight=r.trust_weight,
            created_at=r.created_at
        )
        for r in reports
    ]

@router.get("/reports/{report_id}", response_model=ReportResponse)
def get_report(
    report_id: str,
    db: Session = Depends(get_db)
):
    """Get a specific report"""

    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    return ReportResponse(
        id=str(report.id),
        division_id=report.division_id,
        status_type=report.status_type,
        latitude=report.latitude,
        longitude=report.longitude,
        notes=report.notes,
        source_type=report.source_type,
        trust_weight=report.trust_weight,
        created_at=report.created_at
    )