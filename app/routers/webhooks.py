from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from datetime import datetime, timezone

from app.database import get_db
from app.models import UserSubscription

router = APIRouter()


class WebhookEvent(BaseModel):
    clerk_user_id: str
    event_type: str
    idempotency_key: str


_processed_keys: set[str] = set()


@router.post("/clerk")
async def handle_clerk_webhook(
    event: WebhookEvent, db: AsyncSession = Depends(get_db)
):
    if event.idempotency_key in _processed_keys:
        return {"status": "already_processed", "key": event.idempotency_key}

    result = await db.execute(
        select(UserSubscription).where(
            UserSubscription.clerk_user_id == event.clerk_user_id
        )
    )
    sub = result.scalar_one_or_none()

    if not sub:
        sub = UserSubscription(
            clerk_user_id=event.clerk_user_id, is_premium=True
        )
        db.add(sub)
        await db.commit()
        await db.refresh(sub)

    if event.event_type == "subscription.cancelled":
        sub.is_premium = False
        sub.updated_at = datetime.now(timezone.utc)
        await db.commit()

    _processed_keys.add(event.idempotency_key)

    return {
        "status": "processed",
        "clerk_user_id": event.clerk_user_id,
        "is_premium": sub.is_premium,
    }


@router.get("/subscription/{clerk_user_id}")
async def get_subscription(clerk_user_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(UserSubscription).where(
            UserSubscription.clerk_user_id == clerk_user_id
        )
    )
    sub = result.scalar_one_or_none()
    if not sub:
        raise HTTPException(status_code=404, detail="Subscription not found")
    return {
        "clerk_user_id": sub.clerk_user_id,
        "is_premium": sub.is_premium,
    }
