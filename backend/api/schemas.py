from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, StrictInt, AwareDatetime, model_validator


class SensorReadingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: str
    timestamp: datetime
    x: float
    y: float
    z: float
    mode: str

class SensorBatchPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[2]
    device_id: str = Field(min_length=1, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")
    batch_id: UUID
    start_time: AwareDatetime
    sample_rate_hz: StrictInt = Field(gt=0)
    sample_count: StrictInt = Field(gt=0, le=10000)
    samples: list[tuple[StrictInt, FiniteFloat, FiniteFloat, FiniteFloat]] = Field(max_length=10000)

    @model_validator(mode="after")
    def validate_samples(self):
        if len(self.samples) != self.sample_count:
            raise ValueError("sample_count mismatch")
        offsets = [sample[0] for sample in self.samples]
        if offsets[0] != 0 or any(b <= a for a, b in zip(offsets, offsets[1:])):
            raise ValueError("Invalid sample offsets")
        return self
