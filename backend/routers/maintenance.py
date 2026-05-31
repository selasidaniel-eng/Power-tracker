"""
Maintenance API router - Manage planned maintenance events
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

from ..database import get_db
from ..models import MaintenanceEvent
from ..auth import get_current_admin_user

router = APIRouter()

class MaintenanceCreate(BaseModel):
    """Maintenance event creation"""
    division_id: str
    title: str
    description: Optional[str] = None
    start_time: datetime
    end_time: datetime
    affected_areas: Optional[Dict[str, Any]] = None

class MaintenanceResponse(BaseModel):
    """Maintenance event response"""
    id: str
    division_id: str
    title: str
    description: Optional[str]
    start_time: datetime
    end_time: datetime
    affected_areas: Optional[Dict[str, Any]]
    is_active: bool
    created_at: datetime

@router.post("/maintenance", response_model=MaintenanceResponse)
async def create_maintenance_event(
    maintenance_data: MaintenanceCreate,
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a maintenance event (admin only)"""

    # Check if division exists
    division_query = await db.execute(
        "SELECT id FROM ecg_divisions WHERE id = :division_id",
        {"division_id": maintenance_data.division_id}
    )
    division = division_query.fetchone()
    if not division:
        raise HTTPException(status_code=404, detail="Division not found")

    # Validate times
    if maintenance_data.end_time <= maintenance_data.start_time:
        raise HTTPException(status_code=400, detail="End time must be after start time")

    event = MaintenanceEvent(
        division_id=maintenance_data.division_id,
        title=maintenance_data.title,
        description=maintenance_data.description,
        start_time=maintenance_data.start_time,
        end_time=maintenance_data.end_time,
        affected_areas=maintenance_data.affected_areas,
        created_by=current_user.id
    )

    db.add(event)
    await db.commit()
    await db.refresh(event)

    return MaintenanceResponse(
        id=str(event.id),
        division_id=event.division_id,
        title=event.title,
        description=event.description,
        start_time=event.start_time,
        end_time=event.end_time,
        affected_areas=event.affected_areas,
        is_active=event.is_active,
        created_at=event.created_at
    )

@router.get("/maintenance", response_model=List[MaintenanceResponse])
async def get_maintenance_events(
    division_id: Optional[str] = None,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db)
):
    """Get maintenance events"""

    query = "SELECT * FROM maintenance_events WHERE 1=1"
    params = {}

    if division_id:
        query += " AND division_id = :division_id"
        params["division_id"] = division_id

    if active_only:
        query += " AND is_active = true AND end_time > NOW()"

    query += " ORDER BY start_time"

    result = await db.execute(query, params)
    events = result.fetchall()

    return [
        MaintenanceResponse(
            id=str(e.id),
            division_id=e.division_id,
            title=e.title,
            description=e.description,
            start_time=e.start_time,
            end_time=e.end_time,
            affected_areas=e.affected_areas,
            is_active=e.is_active,
            created_at=e.created_at
        )
        for e in events
    ]

@router.put("/maintenance/{event_id}", response_model=MaintenanceResponse)
async def update_maintenance_event(
    event_id: str,
    maintenance_data: MaintenanceCreate,
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a maintenance event (admin only)"""

    event = await db.get(MaintenanceEvent, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Maintenance event not found")

    # Update fields
    event.division_id = maintenance_data.division_id
    event.title = maintenance_data.title
    event.description = maintenance_data.description
    event.start_time = maintenance_data.start_time
    event.end_time = maintenance_data.end_time
    event.affected_areas = maintenance_data.affected_areas

    await db.commit()
    await db.refresh(event)

    return MaintenanceResponse(
        id=str(event.id),
        division_id=event.division_id,
        title=event.title,
        description=event.description,
        start_time=event.start_time,
        end_time=event.end_time,
        affected_areas=event.affected_areas,
        is_active=event.is_active,
        created_at=event.created_at
    )

@router.delete("/maintenance/{event_id}")
async def delete_maintenance_event(
    event_id: str,
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a maintenance event (admin only)"""

    event = await db.get(MaintenanceEvent, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Maintenance event not found")

    await db.delete(event)
    await db.commit()

    return {"message": f"Maintenance event {event_id} deleted"}