import os
from uuid import uuid4
import pytest
from pathlib import Path

from dotenv import load_dotenv
BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")
@pytest.fixture
def payload():
    return dict(schema_version=2, device_id='raspberry01', batch_id=str(uuid4()), start_time='2026-11-29T12:00:00+00:00', sample_rate_hz=50, sample_count=3, samples=[[0,1.0,2.0,3.0],[20,2.0,3.0,4.0],[40,3.0,4.0,5.0]])
