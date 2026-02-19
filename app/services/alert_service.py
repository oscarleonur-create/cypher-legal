from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.enums import AlertStatus
from app.models.contractor import Contractor
from app.models.document import Document
from app.schemas.extraction import AlertResponse


def _compute_alert_status(expires_at: datetime | None) -> tuple[str, int | None]:
    """Compute alert status and days until expiry."""
    if not expires_at:
        return AlertStatus.NONE, None

    now = datetime.now(timezone.utc)
    delta = expires_at - now
    days = delta.days

    if days < 0:
        return AlertStatus.EXPIRED, days
    elif days <= settings.ALERT_THRESHOLDS[-1]:  # 1 day
        return AlertStatus.URGENT, days
    elif days <= settings.ALERT_THRESHOLDS[-2]:  # 7 days
        return AlertStatus.WARNING, days
    elif days <= settings.ALERT_THRESHOLDS[0]:  # 30 days
        return AlertStatus.UPCOMING, days
    else:
        return AlertStatus.NONE, days


async def get_contractor_alerts(
    db: AsyncSession, contractor_id: uuid.UUID
) -> list[AlertResponse]:
    result = await db.execute(
        select(Document).where(
            Document.contractor_id == contractor_id,
            Document.is_active.is_(True),
            Document.expires_at.isnot(None),
        )
    )

    contractor = await db.get(Contractor, contractor_id)
    contractor_name = (
        f"{contractor.first_name} {contractor.last_name}" if contractor else ""
    )

    alerts = []
    for doc in result.scalars().all():
        status, days = _compute_alert_status(doc.expires_at)
        if status != AlertStatus.NONE:
            # Update the document's alert status
            doc.expiration_alert_status = status
            alerts.append(
                AlertResponse(
                    document_id=doc.id,
                    document_title=doc.title,
                    document_type=doc.document_type,
                    contractor_id=doc.contractor_id,
                    contractor_name=contractor_name,
                    expires_at=doc.expires_at,
                    alert_status=status,
                    days_until_expiry=days,
                )
            )

    await db.flush()
    return sorted(alerts, key=lambda a: a.days_until_expiry or 0)


async def get_all_expiring_alerts(db: AsyncSession) -> list[AlertResponse]:
    result = await db.execute(
        select(Document).where(
            Document.is_active.is_(True),
            Document.expires_at.isnot(None),
        )
    )

    alerts = []
    for doc in result.scalars().all():
        status, days = _compute_alert_status(doc.expires_at)
        if status != AlertStatus.NONE:
            doc.expiration_alert_status = status

            contractor = await db.get(Contractor, doc.contractor_id)
            contractor_name = (
                f"{contractor.first_name} {contractor.last_name}" if contractor else ""
            )

            alerts.append(
                AlertResponse(
                    document_id=doc.id,
                    document_title=doc.title,
                    document_type=doc.document_type,
                    contractor_id=doc.contractor_id,
                    contractor_name=contractor_name,
                    expires_at=doc.expires_at,
                    alert_status=status,
                    days_until_expiry=days,
                )
            )

    await db.flush()
    return sorted(alerts, key=lambda a: a.days_until_expiry or 0)
