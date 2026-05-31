"""
Subscriptions API router - Manage user alert subscriptions
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import List, Optional

from ..database import get_db
from ..models import Subscription, User
from ..auth import get_current_user

router = APIRouter()

class SubscriptionCreate(BaseModel):
    """Subscription creation request"""
    division_id: str
    alert_channels: List[str]  # ['email', 'sms', 'push']

class SubscriptionResponse(BaseModel):
    """Subscription response"""
    id: str
    division_id: str
    alert_channels: List[str]
    is_active: bool
    created_at: str

@router.post("/subscriptions", response_model=SubscriptionResponse)
async def create_subscription(
    subscription_data: SubscriptionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new subscription"""

    # Check if division exists
    division_query = await db.execute(
        "SELECT id FROM ecg_divisions WHERE id = :division_id",
        {"division_id": subscription_data.division_id}
    )
    division = division_query.fetchone()
    if not division:
        raise HTTPException(status_code=404, detail="Division not found")

    # Check if subscription already exists
    existing_query = await db.execute(
        """
        SELECT id FROM subscriptions
        WHERE user_id = :user_id AND division_id = :division_id
        """,
        {"user_id": current_user.id, "division_id": subscription_data.division_id}
    )
    existing = existing_query.fetchone()
    if existing:
        raise HTTPException(status_code=400, detail="Subscription already exists")

    # Create subscription
    subscription = Subscription(
        user_id=current_user.id,
        division_id=subscription_data.division_id,
        alert_channels=subscription_data.alert_channels
    )

    db.add(subscription)
    await db.commit()
    await db.refresh(subscription)

    return SubscriptionResponse(
        id=str(subscription.id),
        division_id=subscription.division_id,
        alert_channels=subscription.alert_channels,
        is_active=subscription.is_active,
        created_at=subscription.created_at.isoformat()
    )

@router.get("/subscriptions", response_model=List[SubscriptionResponse])
async def get_user_subscriptions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's subscriptions"""

    result = await db.execute(
        "SELECT * FROM subscriptions WHERE user_id = :user_id ORDER BY created_at DESC",
        {"user_id": current_user.id}
    )
    subscriptions = result.fetchall()

    return [
        SubscriptionResponse(
            id=str(s.id),
            division_id=s.division_id,
            alert_channels=s.alert_channels,
            is_active=s.is_active,
            created_at=s.created_at.isoformat()
        )
        for s in subscriptions
    ]

@router.put("/subscriptions/{subscription_id}")
async def update_subscription(
    subscription_id: str,
    subscription_data: SubscriptionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a subscription"""

    subscription = await db.get(Subscription, subscription_id)
    if not subscription or subscription.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Subscription not found")

    subscription.alert_channels = subscription_data.alert_channels
    await db.commit()

    return {"message": "Subscription updated"}

@router.delete("/subscriptions/{subscription_id}")
async def delete_subscription(
    subscription_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a subscription"""

    subscription = await db.get(Subscription, subscription_id)
    if not subscription or subscription.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Subscription not found")

    await db.delete(subscription)
    await db.commit()

    return {"message": "Subscription deleted"}