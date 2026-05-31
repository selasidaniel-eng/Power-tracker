"""
Background tasks and scheduling
"""

import asyncio
import logging
from datetime import datetime, timedelta

from .database import get_db
from .core import aggregator
from .config import settings

logger = logging.getLogger(__name__)

async def start_scheduler():
    """Start background task scheduler"""

    logger.info("Starting background task scheduler...")

    while True:
        try:
            # Run periodic tasks
            await run_periodic_tasks()

            # Wait for next cycle
            await asyncio.sleep(300)  # 5 minutes

        except Exception as e:
            logger.error(f"Scheduler error: {e}")
            await asyncio.sleep(60)  # Wait a minute before retrying

async def run_periodic_tasks():
    """Run periodic maintenance tasks"""

    logger.info("Running periodic tasks...")

    # Refresh all division statuses periodically
    await refresh_all_divisions()

    # Clean up old data
    await cleanup_old_data()

    # Process pending alerts
    await process_alerts()

async def refresh_all_divisions():
    """Refresh status for all divisions"""

    try:
        db = await get_db().__aenter__()
        # Get all division IDs
        result = await db.execute("SELECT id FROM ecg_divisions")
        division_ids = [row.id for row in result.fetchall()]

        # Refresh each division
        for division_id in division_ids:
            try:
                await aggregator.update_division_status(db, division_id)
            except Exception as e:
                logger.error(f"Failed to refresh division {division_id}: {e}")

        await db.__aexit__(None, None, None)

    except Exception as e:
        logger.error(f"Error refreshing divisions: {e}")

async def cleanup_old_data():
    """Clean up old data to prevent database bloat"""

    try:
        db = await get_db().__aenter__()

        # Delete reports older than 90 days
        cutoff_date = datetime.utcnow() - timedelta(days=90)
        await db.execute(
            "DELETE FROM reports WHERE created_at < :cutoff_date",
            {"cutoff_date": cutoff_date}
        )

        # Delete old alerts (keep last 30 days)
        alert_cutoff = datetime.utcnow() - timedelta(days=30)
        await db.execute(
            "DELETE FROM alerts WHERE sent_at < :cutoff_date",
            {"cutoff_date": alert_cutoff}
        )

        await db.commit()
        await db.__aexit__(None, None, None)

        logger.info("Old data cleanup completed")

    except Exception as e:
        logger.error(f"Error during data cleanup: {e}")

async def process_alerts():
    """Process pending alerts"""

    # This would implement the alert sending logic
    # For now, it's a placeholder
    pass

# Additional background tasks can be added here