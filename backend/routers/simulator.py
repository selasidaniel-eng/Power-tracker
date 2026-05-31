"""
Simulator API router - Generate fake outage data for testing
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import asyncio
import random
import uuid
import logging

from ..database import get_db
from ..models import SimulationSession, Report, ECGDivision
from ..auth import get_current_admin_user
from ..core import aggregator
from ..config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

class SimulationParameters(BaseModel):
    """Simulation parameters"""
    name: str = Field(..., description="Simulation name")
    description: Optional[str] = Field(None, description="Simulation description")
    target_divisions: List[str] = Field(..., description="Division IDs to target")
    start_time: datetime = Field(default_factory=datetime.utcnow, description="When to start simulation")
    duration_hours: float = Field(1.0, description="How long to run simulation")
    report_frequency_minutes: float = Field(5.0, description="Average time between reports")
    num_simulated_users: int = Field(10, description="Number of simulated users")
    outage_probability: float = Field(0.3, description="Probability of outage vs restoration")
    noise_level: float = Field(0.1, description="Level of false reports (0.0-1.0)")
    cluster_mode: bool = Field(False, description="Create clustered outages")
    rolling_blackouts: bool = Field(False, description="Simulate rolling blackouts")

class SimulationStatus(BaseModel):
    """Simulation status response"""
    id: str
    name: str
    status: str
    parameters: Dict[str, Any]
    started_at: Optional[datetime]
    stopped_at: Optional[datetime]
    reports_generated: int
    created_at: datetime

# Global simulation state
active_simulations: Dict[str, Dict[str, Any]] = {}

@router.post("/simulator/start", response_model=SimulationStatus)
async def start_simulation(
    params: SimulationParameters,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Start a new simulation session"""

    # Validate divisions exist
    for division_id in params.target_divisions:
        division = await db.get(ECGDivision, division_id)
        if not division:
            raise HTTPException(status_code=404, detail=f"Division {division_id} not found")

    # Create simulation session record
    session_id = str(uuid.uuid4())
    session = SimulationSession(
        id=session_id,
        name=params.name,
        description=params.description,
        parameters=params.dict(),
        status="running",
        started_at=datetime.utcnow(),
        created_by=current_user.id
    )

    db.add(session)
    await db.commit()

    # Start simulation in background
    simulation_data = {
        "session_id": session_id,
        "params": params,
        "reports_generated": 0,
        "start_time": datetime.utcnow(),
        "task": None
    }

    task = asyncio.create_task(run_simulation(session_id, params, db))
    simulation_data["task"] = task
    active_simulations[session_id] = simulation_data

    background_tasks.add_task(run_simulation, session_id, params, db)

    return SimulationStatus(
        id=session_id,
        name=params.name,
        status="running",
        parameters=params.dict(),
        started_at=datetime.utcnow(),
        stopped_at=None,
        reports_generated=0,
        created_at=session.created_at
    )

@router.post("/simulator/{session_id}/stop")
async def stop_simulation(
    session_id: str,
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Stop a running simulation"""

    if session_id not in active_simulations:
        raise HTTPException(status_code=404, detail="Simulation not found or not running")

    # Cancel the task
    simulation_data = active_simulations[session_id]
    if simulation_data["task"] and not simulation_data["task"].done():
        simulation_data["task"].cancel()

    # Update session record
    await db.execute(
        """
        UPDATE simulation_sessions
        SET status = 'stopped', stopped_at = :stopped_at
        WHERE id = :session_id
        """,
        {"session_id": session_id, "stopped_at": datetime.utcnow()}
    )
    await db.commit()

    # Clean up
    del active_simulations[session_id]

    return {"message": f"Simulation {session_id} stopped"}

@router.get("/simulator/sessions", response_model=List[SimulationStatus])
async def get_simulation_sessions(
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all simulation sessions"""

    result = await db.execute(
        """
        SELECT ss.*, COUNT(r.id) as reports_generated
        FROM simulation_sessions ss
        LEFT JOIN reports r ON r.source_type = 'simulator'
        AND r.created_at >= ss.started_at
        AND (r.created_at <= ss.stopped_at OR ss.stopped_at IS NULL)
        GROUP BY ss.id
        ORDER BY ss.created_at DESC
        """
    )
    sessions = result.fetchall()

    return [
        SimulationStatus(
            id=str(s.id),
            name=s.name,
            status=s.status,
            parameters=s.parameters,
            started_at=s.started_at,
            stopped_at=s.stopped_at,
            reports_generated=getattr(s, 'reports_generated', 0),
            created_at=s.created_at
        )
        for s in sessions
    ]

@router.delete("/simulator/{session_id}")
async def delete_simulation_session(
    session_id: str,
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a simulation session"""

    session = await db.get(SimulationSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Simulation session not found")

    await db.delete(session)
    await db.commit()

    return {"message": f"Simulation session {session_id} deleted"}

@router.post("/simulator/reset")
async def reset_all_data(
    current_user: dict = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Reset all simulator data (admin only)"""

    # Stop all active simulations
    for session_id in list(active_simulations.keys()):
        if session_id in active_simulations:
            simulation_data = active_simulations[session_id]
            if simulation_data["task"] and not simulation_data["task"].done():
                simulation_data["task"].cancel()
            del active_simulations[session_id]

    # Delete all simulator reports
    await db.execute("DELETE FROM reports WHERE source_type = 'simulator'")
    await db.execute("DELETE FROM simulation_sessions")
    await db.execute("UPDATE division_status SET status = 'unknown', confidence = 0.0, report_count = 0")

    await db.commit()

    return {"message": "All simulator data reset"}

async def run_simulation(session_id: str, params: SimulationParameters, db: AsyncSession):
    """Run the simulation loop"""

    logger.info(f"Starting simulation {session_id}: {params.name}")

    end_time = params.start_time + timedelta(hours=params.duration_hours)
    reports_generated = 0

    try:
        while datetime.utcnow() < end_time:
            # Generate reports
            num_reports = random.randint(1, max(1, int(params.num_simulated_users * 0.1)))

            for _ in range(num_reports):
                await generate_simulated_report(params, db)
                reports_generated += 1

                # Update simulation progress
                if session_id in active_simulations:
                    active_simulations[session_id]["reports_generated"] = reports_generated

            # Wait before next batch
            await asyncio.sleep(params.report_frequency_minutes * 60)

    except asyncio.CancelledError:
        logger.info(f"Simulation {session_id} cancelled")
    except Exception as e:
        logger.error(f"Simulation {session_id} error: {e}")
    finally:
        # Mark as stopped
        await db.execute(
            """
            UPDATE simulation_sessions
            SET status = 'stopped', stopped_at = :stopped_at
            WHERE id = :session_id
            """,
            {"session_id": session_id, "stopped_at": datetime.utcnow()}
        )
        await db.commit()

        if session_id in active_simulations:
            del active_simulations[session_id]

        logger.info(f"Simulation {session_id} completed. Generated {reports_generated} reports")

async def generate_simulated_report(params: SimulationParameters, db: AsyncSession):
    """Generate a single simulated report"""

    # Select random division
    division_id = random.choice(params.target_divisions)

    # Get division center for GPS coordinates
    division_query = await db.execute(
        "SELECT center_lat, center_lng FROM ecg_divisions WHERE id = :division_id",
        {"division_id": division_id}
    )
    division = division_query.fetchone()

    if not division:
        return

    # Generate GPS coordinates with some randomness around center
    lat_offset = random.uniform(-0.01, 0.01)  # ~1km radius
    lng_offset = random.uniform(-0.01, 0.01)
    latitude = division.center_lat + lat_offset
    longitude = division.center_lng + lng_offset

    # Determine status type
    if random.random() < params.noise_level:
        # False report
        status_type = 'on' if random.random() < params.outage_probability else 'off'
    else:
        # Realistic report
        status_type = 'off' if random.random() < params.outage_probability else 'on'

    # Create report
    report = Report(
        id=str(uuid.uuid4()),
        division_id=division_id,
        status_type=status_type,
        latitude=latitude,
        longitude=longitude,
        accuracy=random.uniform(5.0, 50.0),
        notes=f"Simulated report - {params.name}",
        source_type="simulator",
        trust_weight=0.8,  # Slightly lower trust for simulated data
        is_verified=True
    )

    db.add(report)
    await db.commit()

    # Process the report
    await aggregator.process_new_report(db, report)