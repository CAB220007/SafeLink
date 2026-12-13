from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AlarmTrigger(BaseModel):
    message: str | None = None


class AlarmOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: int
    triggered_at: datetime
    status: str
    message: str | None


class SmsLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    contact_id: int | None
    twilio_sid: str | None
    status: str
    created_at: datetime


class AlarmDetail(AlarmOut):
    sms_logs: list[SmsLogOut] = []
