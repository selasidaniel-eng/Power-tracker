"""
Core business logic for power status aggregation and quorum rules
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, and_, desc
import logging

from .config import settings
from .models import Report, DivisionStatus, ECGDivision
from .websocket import manager

logger = logging.getLogger(__name__)

class StatusAggregator:
    """Aggregates reports to determine division power status"""

    def __init__(self):
        self.quorum_threshold_outage = settings.outage_quorum_threshold
        self.quorum_threshold_restore = settings.restore_quorum_threshold
        self.time_window = timedelta(minutes=settings.quorum_time_window_minutes)

    async def aggregate_division_status(self, db: AsyncSession, division_id: str) -> Dict:
        """Aggregate reports for a division to determine current status"""

        # Get recent reports within time window
        cutoff_time = datetime.utcnow() - self.time_window

        reports_query = await db.execute(
            """
            SELECT status_type, COUNT(*) as count, AVG(trust_weight) as avg_trust
            FROM reports
            WHERE division_id = :division_id
            AND created_at >= :cutoff_time
            GROUP BY status_type
            """,
            {"division_id": division_id, "cutoff_time": cutoff_time}
        )
        report_counts = reports_query.fetchall()

        # Count reports by type
        outage_reports = 0
        restore_reports = 0
        total_weight = 0.0

        for row in report_counts:
            if row.status_type == 'off':
                outage_reports = row.count
                total_weight += row.avg_trust or 1.0
            elif row.status_type == 'on':
                restore_reports = row.count
                total_weight += row.avg_trust or 1.0

        total_reports = outage_reports + restore_reports

        # Determine status based on quorum rules
        status = "unknown"
        confidence = 0.0

        if total_reports >= max(self.quorum_threshold_outage, self.quorum_threshold_restore):
            if outage_reports >= self.quorum_threshold_outage:
                status = "off"
                confidence = min(outage_reports / total_reports, 1.0)
            elif restore_reports >= self.quorum_threshold_restore:
                status = "on"
                confidence = min(restore_reports / total_reports, 1.0)
            else:
                status = "mixed"
                confidence = 0.5  # Low confidence for mixed signals
        else:
            # Not enough reports for confident determination
            status = "unknown"
            confidence = 0.0

        # Get last report time
        last_report_query = await db.execute(
            """
            SELECT created_at FROM reports
            WHERE division_id = :division_id
            ORDER BY created_at DESC
            LIMIT 1
            """,
            {"division_id": division_id}
        )
        last_report = last_report_query.fetchone()
        last_report_at = last_report.created_at if last_report else None

        # Calculate outage duration if currently out
        outage_duration = None
        outage_started_at = None

        if status == "off":
            # Find when outage started (first 'off' report in current outage period)
            outage_start_query = await db.execute(
                """
                SELECT created_at FROM reports
                WHERE division_id = :division_id
                AND status_type = 'off'
                AND created_at >= (
                    SELECT COALESCE(MAX(created_at), '1900-01-01'::timestamp)
                    FROM reports
                    WHERE division_id = :division_id
                    AND status_type = 'on'
                )
                ORDER BY created_at ASC
                LIMIT 1
                """,
                {"division_id": division_id}
            )
            outage_start = outage_start_query.fetchone()
            if outage_start:
                outage_started_at = outage_start.created_at
                outage_duration = int((datetime.utcnow() - outage_started_at).total_seconds() / 60)

        return {
            "division_id": division_id,
            "status": status,
            "confidence": confidence,
            "report_count": total_reports,
            "outage_reports": outage_reports,
            "restore_reports": restore_reports,
            "last_report_at": last_report_at.isoformat() if last_report_at else None,
            "outage_started_at": outage_started_at.isoformat() if outage_started_at else None,
            "outage_duration_minutes": outage_duration
        }

    async def update_division_status(self, db: AsyncSession, division_id: str) -> DivisionStatus:
        """Update the stored status for a division"""

        # Get current aggregated status
        status_data = await self.aggregate_division_status(db, division_id)

        # Get or create status record
        status_query = await db.execute(
            "SELECT * FROM division_status WHERE division_id = :division_id",
            {"division_id": division_id}
        )
        status_record = status_query.fetchone()

        if status_record:
            # Update existing
            await db.execute(
                """
                UPDATE division_status
                SET status = :status,
                    confidence = :confidence,
                    report_count = :report_count,
                    last_report_at = :last_report_at,
                    outage_started_at = :outage_started_at,
                    outage_duration_minutes = :outage_duration_minutes
                WHERE division_id = :division_id
                """,
                {
                    "status": status_data["status"],
                    "confidence": status_data["confidence"],
                    "report_count": status_data["report_count"],
                    "last_report_at": status_data["last_report_at"],
                    "outage_started_at": status_data["outage_started_at"],
                    "outage_duration_minutes": status_data["outage_duration_minutes"],
                    "division_id": division_id
                }
            )
        else:
            # Create new
            await db.execute(
                """
                INSERT INTO division_status
                (division_id, status, confidence, report_count, last_report_at, outage_started_at, outage_duration_minutes)
                VALUES (:division_id, :status, :confidence, :report_count, :last_report_at, :outage_started_at, :outage_duration_minutes)
                """,
                {
                    "division_id": division_id,
                    "status": status_data["status"],
                    "confidence": status_data["confidence"],
                    "report_count": status_data["report_count"],
                    "last_report_at": status_data["last_report_at"],
                    "outage_started_at": status_data["outage_started_at"],
                    "outage_duration_minutes": status_data["outage_duration_minutes"]
                }
            )

        await db.commit()

        # Broadcast update via WebSocket
        await manager.send_status_update(division_id, status_data)

        return status_data

    async def process_new_report(self, db: AsyncSession, report: Report):
        """Process a new report and update division status"""
        logger.info(f"Processing new report for division {report.division_id}")

        # Update division status
        await self.update_division_status(db, report.division_id)

        # Check for alert conditions
        await self.check_alert_conditions(db, report.division_id)

    async def check_alert_conditions(self, db: AsyncSession, division_id: str):
        """Check if alerts should be sent for a division"""
        # Get current status
        status_data = await self.aggregate_division_status(db, division_id)

        if status_data["status"] == "off" and status_data["confidence"] > 0.6:
            # Send outage alerts
            await self.send_outage_alerts(db, division_id, status_data)
        elif status_data["status"] == "on" and status_data["confidence"] > 0.6:
            # Send restoration alerts
            await self.send_restoration_alerts(db, division_id, status_data)

    async def send_outage_alerts(self, db: AsyncSession, division_id: str, status_data: Dict):
        """Send outage start alerts to subscribers"""
        # This will be implemented in the alerts module
        pass

    async def send_restoration_alerts(self, db: AsyncSession, division_id: str, status_data: Dict):
        """Send power restoration alerts to subscribers"""
        # This will be implemented in the alerts module
        pass

# Global aggregator instance
aggregator = StatusAggregator()