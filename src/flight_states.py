"""State and reference data structures for the planar tail-sitter simulation."""
from dataclasses import dataclass
import math


@dataclass
class FlightState:
    time_s: float = 0.0
    x_m: float = 0.0
    z_m: float = 0.0
    vx_m_s: float = 0.0
    vz_m_s: float = 0.0
    pitch_rad: float = math.pi / 2
    pitch_rate_rad_s: float = 0.0
    battery_energy_wh: float = 0.0

    @property
    def speed_m_s(self) -> float:
        return math.hypot(self.vx_m_s, self.vz_m_s)

    @property
    def altitude_m(self) -> float:
        return self.z_m


@dataclass(frozen=True)
class FlightReference:
    phase: str
    vx_m_s: float
    vz_m_s: float
    pitch_rad: float
    ax_m_s2: float = 0.0
    az_m_s2: float = 0.0
    progress: float = 0.0
    target_altitude_m: float = 0.0
