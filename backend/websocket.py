"""
WebSocket manager for real-time updates
"""

from typing import Dict, List, Set
from fastapi import WebSocket
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class ConnectionManager:
    """WebSocket connection manager"""

    def __init__(self):
        # Active connections by division
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # All active connections
        self.all_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket, divisions: List[str] = None):
        """Connect a WebSocket client"""
        await websocket.accept()
        self.all_connections.add(websocket)

        if divisions:
            for division_id in divisions:
                if division_id not in self.active_connections:
                    self.active_connections[division_id] = set()
                self.active_connections[division_id].add(websocket)

        logger.info(f"WebSocket connected. Total connections: {len(self.all_connections)}")

    def disconnect(self, websocket: WebSocket):
        """Disconnect a WebSocket client"""
        self.all_connections.discard(websocket)

        # Remove from division-specific connections
        for division_connections in self.active_connections.values():
            division_connections.discard(websocket)

        # Clean up empty division sets
        self.active_connections = {
            k: v for k, v in self.active_connections.items() if v
        }

        logger.info(f"WebSocket disconnected. Total connections: {len(self.all_connections)}")

    async def broadcast_to_division(self, division_id: str, message: dict):
        """Broadcast message to all clients subscribed to a division"""
        if division_id in self.active_connections:
            disconnected = set()
            for websocket in self.active_connections[division_id]:
                try:
                    await websocket.send_json(message)
                except Exception as e:
                    logger.error(f"Failed to send message to websocket: {e}")
                    disconnected.add(websocket)

            # Clean up disconnected websockets
            for ws in disconnected:
                self.disconnect(ws)

    async def broadcast_global(self, message: dict):
        """Broadcast message to all connected clients"""
        disconnected = set()
        for websocket in self.all_connections:
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.error(f"Failed to send message to websocket: {e}")
                disconnected.add(websocket)

        # Clean up disconnected websockets
        for ws in disconnected:
            self.disconnect(ws)

    async def send_status_update(self, division_id: str, status_data: dict):
        """Send division status update"""
        message = {
            "type": "status_update",
            "division_id": division_id,
            "data": status_data,
            "timestamp": datetime.utcnow().isoformat()
        }
        await self.broadcast_to_division(division_id, message)

    async def send_alert(self, division_id: str, alert_data: dict):
        """Send alert notification"""
        message = {
            "type": "alert",
            "division_id": division_id,
            "data": alert_data,
            "timestamp": datetime.utcnow().isoformat()
        }
        await self.broadcast_to_division(division_id, message)

    async def send_maintenance_update(self, division_id: str, maintenance_data: dict):
        """Send maintenance update"""
        message = {
            "type": "maintenance_update",
            "division_id": division_id,
            "data": maintenance_data,
            "timestamp": datetime.utcnow().isoformat()
        }
        await self.broadcast_to_division(division_id, message)

# Global connection manager instance
manager = ConnectionManager()