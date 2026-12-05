"""Generate a smooth, phase-based reference for a tail-sitting VTOL mission.

The trajectory is a simplified planar demonstration. It is not a 3-D route planner.
"""
from dataclasses import dataclass
import math
from .flight_states import FlightReference
from .parameters import VTOLParameters, DEFAULTS


def smoothstep(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


@dataclass(frozen=True)
class MissionSchedule:
    takeoff_s: float
    transition_out_s: float
    cruise_s: float
    transition_back_s: float
    landing_s: float

    @property
    def total_duration_s(self) -> float:
        return self.takeoff_s + self.transition_out_s + self.cruise_s + self.transition_back_s + self.landing_s

    @classmethod
    def from_parameters(cls, distance_m: float, p: VTOLParameters = DEFAULTS) -> "MissionSchedule":
        if distance_m <= 0:
            raise ValueError("distance_m must be positive")
        cruise_s = distance_m / p.cruise_speed_m_s
        return cls(p.takeoff_duration_s, p.transition_duration_s, cruise_s,
                   p.transition_back_duration_s, p.landing_duration_s)


def reference_at(time_s: float, distance_m: float, p: VTOLParameters = DEFAULTS) -> FlightReference:
    """Return desired planar velocity and nominal attitude for the mission phase."""
    s = MissionSchedule.from_parameters(distance_m, p)
    t = max(0.0, time_s)
    t1 = s.takeoff_s
    t2 = t1 + s.transition_out_s
    t3 = t2 + s.cruise_s
    t4 = t3 + s.transition_back_s
    t5 = t4 + s.landing_s

    if t < t1:
        u = smoothstep(t / s.takeoff_s)
        target_altitude = p.climb_speed_m_s * s.takeoff_s * u
        return FlightReference("Vertical take-off", 0.0, p.climb_speed_m_s * u,
                               math.pi / 2, 0.0, p.climb_speed_m_s / s.takeoff_s,
                               u, target_altitude)

    if t < t2:
        u = smoothstep((t - t1) / s.transition_out_s)
        # The reference accelerates horizontally while holding the initial
        # take-off altitude. The nominal pitch corridor rotates toward cruise.
        vx = p.cruise_speed_m_s * u
        vz = 0.0
        pitch = (math.pi / 2) * (1.0 - u) + math.radians(5.0) * u
        return FlightReference("Hover-to-cruise transition", vx, vz,
                               pitch, progress=u,
                               target_altitude_m=p.climb_speed_m_s * s.takeoff_s)

    if t < t3:
        return FlightReference("Cruise", p.cruise_speed_m_s, 0.0,
                               math.radians(5.0), progress=1.0,
                               target_altitude_m=p.climb_speed_m_s * s.takeoff_s)

    if t < t4:
        u = smoothstep((t - t3) / s.transition_back_s)
        # Decelerate along the horizontal axis while the nominal pitch
        # corridor returns toward the upright hover attitude.
        vx = p.cruise_speed_m_s * (1.0 - u)
        vz = 0.0
        pitch = math.radians(5.0) * (1.0 - u) + (math.pi / 2) * u
        return FlightReference("Cruise-to-hover transition", vx, vz,
                               pitch, progress=u,
                               target_altitude_m=p.climb_speed_m_s * s.takeoff_s)

    if t < t5:
        u = smoothstep((t - t4) / s.landing_s)
        target_altitude = p.climb_speed_m_s * s.takeoff_s * (1.0 - u)
        return FlightReference("Vertical landing", 0.0, -p.descent_speed_m_s * u,
                               math.pi / 2, 0.0, -p.descent_speed_m_s / s.landing_s,
                               u, target_altitude)

    return FlightReference("Mission complete", 0.0, 0.0, math.pi / 2,
                           progress=1.0, target_altitude_m=0.0)
