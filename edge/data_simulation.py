"""Synthetic accelerometer signals; labels never enter the wire payload."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from math import sin, cos, pi
from random import Random
from typing import Iterator

try:
    from .models import Sample
except ImportError:
    from models import Sample


@dataclass(frozen=True)
class Activity:
    mode: str
    duration_seconds: float


@dataclass(frozen=True)
class LabeledSample:
    sample: Sample
    mode: str
    step: bool


DEFAULT_SCENARIO = (
    Activity('rest', 30), Activity('walking', 60),
    Activity('shaking', 10), Activity('walking', 60),
    Activity('rest', 30), Activity('running', 60),
    Activity('vehicle', 50),
)


def simulate(scenario=DEFAULT_SCENARIO, sample_rate_hz=50, seed=42,
             start_time=None) -> Iterator[LabeledSample]:
    if not 25 <= sample_rate_hz <= 200:
        raise ValueError('Use a sampling rate between 25 and 200 Hz')
    rng = Random(seed)
    start = start_time or datetime.now(timezone.utc)
    index = 0
    for activity in scenario:
        mode = activity.mode
        if mode not in {'rest', 'walking', 'running', 'shaking', 'vehicle'}:
            raise ValueError(f'Unknown activity: {mode}')
        if activity.duration_seconds <= 0:
            raise ValueError('Duration must be positive')
        phase = 0.0
        # Different sensor orientation for each activity segment.
        roll, pitch = rng.uniform(-pi, pi), rng.uniform(-pi/2, pi/2)
        cr, sr, cp, sp = cos(roll), sin(roll), cos(pitch), sin(pitch)
        for j in range(round(activity.duration_seconds * sample_rate_hz)):
            t = j / sample_rate_hz
            x, y, z = 0.0, 0.0, 9.81
            step = False
            if mode in {'walking', 'running'}:
                frequency, amplitude = (1.8, 2.5) if mode == 'walking' else (2.8, 5.0)
                previous = int(phase / (2*pi))
                phase += 2*pi*frequency*(1+0.08*sin(2*pi*0.2*t)+rng.uniform(-0.04,0.04))/sample_rate_hz
                step = int(phase / (2*pi)) > previous
                x += amplitude*0.45*sin(phase/2)
                y += amplitude*0.3*cos(phase)
                z += amplitude*(sin(phase)+0.25*sin(2*phase))
            elif mode == 'shaking':
                x += 5*sin(2*pi*4*t)+rng.gauss(0, 2)
                y += 4*cos(2*pi*3*t)+rng.gauss(0, 2)
                z += 3*sin(2*pi*5*t)+rng.gauss(0, 2)
            elif mode == 'vehicle':
                x += 0.8*sin(2*pi*0.6*t)
                y += 0.4*sin(2*pi*7*t)
                z += 0.6*sin(2*pi*10*t)
            # Rotate gravity and motion together into sensor coordinates.
            y, z = cr*y-sr*z, sr*y+cr*z
            x, z = cp*x+sp*z, -sp*x+cp*z
            sample = Sample(start+timedelta(seconds=index/sample_rate_hz),
                            x+rng.gauss(0,0.08), y+rng.gauss(0,0.08), z+rng.gauss(0,0.08))
            yield LabeledSample(sample, mode, step)
            index += 1
