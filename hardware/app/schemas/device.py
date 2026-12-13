from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict


class DeviceCreate(BaseModel):
    name: str = Field(default="Mein ESP32", min_length=1, max_length=100)


class DeviceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    device_token: str
    last_seen: datetime | None
    battery: int | None
    created_at: datetime
