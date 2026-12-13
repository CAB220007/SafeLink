import asyncio
import logging
from typing import Iterable

from sqlalchemy.ext.asyncio import AsyncSession
from twilio.base.exceptions import TwilioRestException
from twilio.rest import Client

from app.config import settings
from app.database import SessionLocal
from app.models.alarm import SmsLog
from app.models.contact import Contact
from app.models.device import Device


logger = logging.getLogger(__name__)


def _get_twilio_client() -> Client | None:
    if not settings.TWILIO_SID or not settings.TWILIO_TOKEN:
        logger.warning('Twilio credentials missing. SMS disabled.')
        return None
    return Client(settings.TWILIO_SID, settings.TWILIO_TOKEN)


def _send_sms_sync(to: str, body: str) -> str:
    client = _get_twilio_client()
    if client is None:
        raise RuntimeError('Twilio not configured')
    msg = client.messages.create(
        body=body,
        from_=settings.TWILIO_NUMBER,
        to=to,
    )
    return msg.sid


def build_alarm_message(device: Device, contact: Contact, custom: str | None) -> str:
    parts = [
        f'ALARM von Gerät "{device.name}"!',
        'Der Notfallknopf wurde gedrückt.',
    ]
    if custom:
        parts.append(f'Nachricht: {custom}')
    parts.append(f'Kontakt: {contact.name}')
    return ' '.join(parts)


async def send_alarm_sms(
    alarm_id: int,
    contacts: Iterable[Contact],
    device: Device,
    custom_message: str | None = None,
) -> None:
    '''Sendet SMS an alle Kontakte und loggt in sms_logs.'''
    loop = asyncio.get_running_loop()
    contacts_list = list(contacts)

    async with SessionLocal() as db:
        for contact in contacts_list:
            body = build_alarm_message(device, contact, custom_message)
            twilio_sid: str | None = None
            status = 'failed'
            try:
                twilio_sid = await loop.run_in_executor(
                    None, _send_sms_sync, contact.phone, body
                )
                status = 'sent'
                logger.info(f'SMS an {contact.phone} gesendet (SID {twilio_sid})')
            except TwilioRestException as e:
                status = 'failed'
                logger.error(f'Twilio-Fehler an {contact.phone}: {e}')
            except Exception as e:
                status = 'failed'
                logger.error(f'Unerwarteter Fehler an {contact.phone}: {e}')

            db.add(SmsLog(
                alarm_id=alarm_id,
                contact_id=contact.id,
                twilio_sid=twilio_sid,
                status=status,
            ))

        await db.commit()
