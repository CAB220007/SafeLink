from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.deps import get_db, get_current_user
from app.models.user import User
from app.models.device import Device
from app.models.contact import Contact
from app.models.alarm import Alarm
from app.schemas.alarm import AlarmTrigger, AlarmOut, AlarmDetail
from app.services.sms import send_alarm_sms
from app.services.email import send_alarm_email


router = APIRouter(prefix='/alarm', tags=['alarm'])


@router.post('', response_model=AlarmOut, status_code=201)
async def trigger_alarm(
    payload: AlarmTrigger,
    background: BackgroundTasks,
    x_device_token: str = Header(..., alias='X-Device-Token'),
    db: AsyncSession = Depends(get_db),
):
    device = (await db.execute(
        select(Device)
        .where(Device.device_token == x_device_token)
        .options(selectinload(Device.user))
    )).scalar_one_or_none()

    if device is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Invalid device token',
        )

    contacts_result = await db.execute(
        select(Contact)
        .where(Contact.user_id == device.user_id)
        .order_by(Contact.priority)
    )
    contacts = contacts_result.scalars().all()

    if not contacts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='No emergency contacts configured',
        )

    alarm = Alarm(
        device_id=device.id,
        status='pending',
        message=payload.message,
    )
    db.add(alarm)
    await db.commit()
    await db.refresh(alarm)

    # SMS im Hintergrund
    background.add_task(
        send_alarm_sms,
        alarm.id,
        contacts,
        device,
        payload.message,
    )

    # E-Mail an jeden Kontakt mit E-Mail-Adresse
    for contact in contacts:
        if contact.email:
            background.add_task(
                send_alarm_email,
                to_email=contact.email,
                device_name=device.name,
                contact_name=contact.name,
                message=payload.message,
            )

    return alarm


@router.get('', response_model=list[AlarmDetail])
async def list_alarms(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Alarm)
        .join(Device)
        .where(Device.user_id == current_user.id)
        .options(selectinload(Alarm.sms_logs))
        .order_by(Alarm.triggered_at.desc())
    )
    return result.scalars().all()
