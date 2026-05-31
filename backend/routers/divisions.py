"""
Divisions API router - Manage ECG operational divisions
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional

from ..database import get_db
from ..models import ECGDivision
from ..auth import get_current_admin_user

router = APIRouter()

class DivisionCreate(BaseModel):
    """Division creation request"""
    id: str = Field(..., description="Division ID")
    name: str = Field(..., description="Division name")
    region: str = Field(..., description="Region name")
    center_lat: float = Field(..., description="Center latitude")
    center_lng: float = Field(..., description="Center longitude")
    population_estimate: Optional[int] = Field(None, description="Population estimate")
    geometry_wkt: Optional[str] = Field(None, description="Geometry in WKT format")

class DivisionResponse(BaseModel):
    """Division response"""
    id: str = Field(..., description="Division ID")
    name: str = Field(..., description="Division name")
    region: str = Field(..., description="Region name")
    center_lat: float = Field(..., description="Center latitude")
    center_lng: float = Field(..., description="Center longitude")
    population_estimate: Optional[int] = Field(None, description="Population estimate")
    geometry: Optional[str] = Field(None, description="Geometry data")

@router.get("/divisions", response_model=List[DivisionResponse])
async def get_divisions(
    region: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """Get all ECG divisions"""

    query = "SELECT * FROM ecg_divisions"
    params = {}

    if region:
        query += " WHERE region = :region"
        params["region"] = region

    query += " ORDER BY name"

    result = await db.execute(query, params)
    divisions = result.fetchall()

    return [
        DivisionResponse(
            id=d.id,
            name=d.name,
            region=d.region,
            center_lat=d.center_lat,
            center_lng=d.center_lng,
            population_estimate=d.population_estimate,
            geometry=str(d.geometry) if d.geometry else None
        )
        for d in divisions
    ]

@router.get("/divisions/{division_id}", response_model=DivisionResponse)
async def get_division(
    division_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific division"""

    division = await db.get(ECGDivision, division_id)
    if not division:
        raise HTTPException(status_code=404, detail="Division not found")

    return DivisionResponse(
        id=division.id,
        name=division.name,
        region=division.region,
        center_lat=division.center_lat,
        center_lng=division.center_lng,
        population_estimate=division.population_estimate,
        geometry=str(division.geometry) if division.geometry else None
    )

@router.post("/divisions", response_model=DivisionResponse)
async def create_division(
    division_data: DivisionCreate,
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new division (admin only)"""

    # Check if division already exists
    existing = await db.get(ECGDivision, division_data.id)
    if existing:
        raise HTTPException(status_code=400, detail="Division already exists")

    # Create geometry from WKT if provided
    geometry = None
    if division_data.geometry_wkt:
        from geoalchemy2 import WKTElement
        geometry = WKTElement(division_data.geometry_wkt, srid=4326)

    division = ECGDivision(
        id=division_data.id,
        name=division_data.name,
        region=division_data.region,
        center_lat=division_data.center_lat,
        center_lng=division_data.center_lng,
        population_estimate=division_data.population_estimate,
        geometry=geometry
    )

    db.add(division)
    await db.commit()
    await db.refresh(division)

    return DivisionResponse(
        id=division.id,
        name=division.name,
        region=division.region,
        center_lat=division.center_lat,
        center_lng=division.center_lng,
        population_estimate=division.population_estimate,
        geometry=str(division.geometry) if division.geometry else None
    )

@router.put("/divisions/{division_id}", response_model=DivisionResponse)
async def update_division(
    division_id: str,
    division_data: DivisionCreate,
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a division (admin only)"""

    division = await db.get(ECGDivision, division_id)
    if not division:
        raise HTTPException(status_code=404, detail="Division not found")

    # Update fields
    division.name = division_data.name
    division.region = division_data.region
    division.center_lat = division_data.center_lat
    division.center_lng = division_data.center_lng
    division.population_estimate = division_data.population_estimate

    if division_data.geometry_wkt:
        from geoalchemy2 import WKTElement
        division.geometry = WKTElement(division_data.geometry_wkt, srid=4326)

    await db.commit()
    await db.refresh(division)

    return DivisionResponse(
        id=division.id,
        name=division.name,
        region=division.region,
        center_lat=division.center_lat,
        center_lng=division.center_lng,
        population_estimate=division.population_estimate,
        geometry=str(division.geometry) if division.geometry else None
    )

@router.delete("/divisions/{division_id}")
async def delete_division(
    division_id: str,
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a division (admin only)"""

    division = await db.get(ECGDivision, division_id)
    if not division:
        raise HTTPException(status_code=404, detail="Division not found")

    await db.delete(division)
    await db.commit()

    return {"message": f"Division {division_id} deleted"}

@router.get("/divisions/regions")
async def get_regions(db: AsyncSession = Depends(get_db)):
    """Get list of all regions"""

    result = await db.execute(
        "SELECT DISTINCT region FROM ecg_divisions ORDER BY region"
    )
    regions = result.fetchall()

    return {"regions": [r.region for r in regions]}