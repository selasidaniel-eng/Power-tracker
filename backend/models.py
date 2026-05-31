"""
Database models for Ghana Power Outage Tracker
"""

from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text, ForeignKey, Index
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

Base = declarative_base()

class User(Base):
    """User model"""
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, nullable=True)
    phone = Column(String(20), unique=True, nullable=True)
    username = Column(String(50), unique=True, nullable=True)
    hashed_password = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    reputation_score = Column(Float, default=1.0)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    reports = relationship("Report", back_populates="user")
    subscriptions = relationship("Subscription", back_populates="user")

class ECGDivision(Base):
    """ECG operational division model"""
    __tablename__ = "ecg_divisions"

    id = Column(String(10), primary_key=True)  # ECG division code
    name = Column(String(100), nullable=False)
    region = Column(String(50))
    geometry = Column(Text)  # Store as WKT text for SQLite
    center_lat = Column(Float)
    center_lng = Column(Float)
    population_estimate = Column(Integer)
    created_at = Column(DateTime, server_default=func.now())

    # Relationships
    reports = relationship("Report", back_populates="division")
    status_snapshots = relationship("DivisionStatus", back_populates="division")
    subscriptions = relationship("Subscription", back_populates="division")
    maintenance_events = relationship("MaintenanceEvent", back_populates="division")

class Report(Base):
    """Power outage/restoration report"""
    __tablename__ = "reports"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    division_id = Column(String(10), ForeignKey("ecg_divisions.id"), nullable=False)
    status_type = Column(String(10), nullable=False)  # 'off', 'on'
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    accuracy = Column(Float)  # GPS accuracy in meters
    notes = Column(Text)
    source_type = Column(String(20), default="user")  # 'user', 'simulator', 'admin'
    trust_weight = Column(Float, default=1.0)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())

    # Indexes
    __table_args__ = (
        Index('idx_reports_division_created', 'division_id', 'created_at'),
        Index('idx_reports_location', 'latitude', 'longitude'),
    )

    # Relationships
    user = relationship("User", back_populates="reports")
    division = relationship("ECGDivision", back_populates="reports")

class DivisionStatus(Base):
    """Current status snapshot for each division"""
    __tablename__ = "division_status"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    division_id = Column(String(10), ForeignKey("ecg_divisions.id"), nullable=False)
    status = Column(String(20), nullable=False)  # 'on', 'off', 'mixed', 'unknown'
    confidence = Column(Float, default=0.0)  # 0.0 to 1.0
    report_count = Column(Integer, default=0)
    last_report_at = Column(DateTime)
    outage_started_at = Column(DateTime)
    outage_duration_minutes = Column(Integer)
    created_at = Column(DateTime, server_default=func.now())

    # Relationships
    division = relationship("ECGDivision", back_populates="status_snapshots")

class Subscription(Base):
    """User subscriptions for alerts"""
    __tablename__ = "subscriptions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    division_id = Column(String(10), ForeignKey("ecg_divisions.id"), nullable=False)
    alert_channels = Column(JSON)  # ['email', 'sms', 'push']
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="subscriptions")
    division = relationship("ECGDivision", back_populates="subscriptions")

class Alert(Base):
    """Sent alerts"""
    __tablename__ = "alerts"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    subscription_id = Column(String(36), ForeignKey("subscriptions.id"), nullable=False)
    alert_type = Column(String(20), nullable=False)  # 'outage_start', 'restoration', 'maintenance'
    channel = Column(String(10), nullable=False)  # 'email', 'sms', 'push'
    message = Column(Text, nullable=False)
    sent_at = Column(DateTime, server_default=func.now())
    delivery_status = Column(String(20), default="pending")  # 'pending', 'sent', 'failed'

class MaintenanceEvent(Base):
    """Planned maintenance events"""
    __tablename__ = "maintenance_events"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    division_id = Column(String(10), ForeignKey("ecg_divisions.id"), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    affected_areas = Column(JSON)  # Additional areas affected
    created_by = Column(String(36), ForeignKey("users.id"))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())

    # Relationships
    division = relationship("ECGDivision", back_populates="maintenance_events")

class SimulationSession(Base):
    """Simulator session tracking"""
    __tablename__ = "simulation_sessions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(100), nullable=False)
    description = Column(Text)
    parameters = Column(JSON)  # Simulation parameters
    status = Column(String(20), default="stopped")  # 'running', 'stopped', 'paused'
    started_at = Column(DateTime)
    stopped_at = Column(DateTime)
    created_by = Column(String(36), ForeignKey("users.id"))
    created_at = Column(DateTime, server_default=func.now())

class AuditLog(Base):
    """Audit log for admin actions"""
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"))
    action = Column(String(100), nullable=False)
    resource_type = Column(String(50), nullable=False)
    resource_id = Column(String(100))
    details = Column(JSON)
    ip_address = Column(String(45))  # IPv6 support
    user_agent = Column(Text)
    created_at = Column(DateTime, server_default=func.now())