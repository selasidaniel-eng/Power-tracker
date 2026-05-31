"""
Database connection and initialization
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
import logging
from typing import Generator

from .config import settings
from .models import Base

logger = logging.getLogger(__name__)

# Create sync engine for SQLite
engine = create_engine(
    settings.database_url,
    echo=False,  # Set to True for SQL debugging
    connect_args={"check_same_thread": False},  # Needed for SQLite
)

# Create sync session factory
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)

def init_db() -> None:
    """Initialize database tables"""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise

def get_db() -> Generator[Session, None, None]:
    """Dependency for database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Redis connection (for caching and WebSocket pub/sub)
import redis.asyncio as redis

redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)

async def get_redis():
    """Dependency for Redis client"""
    return redis_client