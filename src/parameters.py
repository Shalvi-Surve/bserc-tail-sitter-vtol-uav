"""Central parameter definitions for the AEROTILT conceptual tail-sitter model.

All values are illustrative research assumptions. They are not aircraft specifications.
"""
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class VTOLParameters:
    # Vehicle mass and geometry
    mass_kg: float = 6.5
    wing_area_m2: float = 0.65
    wingspan_m: float = 2.0
    oswald_efficiency: float = 0.82
    cd0: float = 0.035
    cl_alpha_per_rad: float = 4.5
    cl_max: float = 1.20
    high_alpha_drag_factor: float = 2.0

    # Propulsion: aggregate values for the complete vehicle
    max_thrust_n: float = 95.0
    total_prop_disk_area_m2: float = 0.18
    propulsive_efficiency: float = 0.72
    motor_efficiency: float = 0.90
    max_electrical_power_w: float = 2200.0
    battery_capacity_wh: float = 700.0

    # Environment
    air_density_kg_m3: float = 1.225
    gravity_m_s2: float = 9.80665

    # Attitude/control limits
    pitch_inertia_kg_m2: float = 0.42
    max_pitch_deg: float = 100.0
    min_pitch_deg: float = -10.0
    max_pitch_rate_deg_s: float = 55.0
    max_pitch_accel_deg_s2: float = 180.0
    attitude_kp: float = 7.0
    attitude_kd: float = 3.8
    velocity_kp: float = 0.85
    altitude_kp: float = 0.55
    altitude_pitch_gain_deg_per_m: float = 0.15
    max_altitude_pitch_correction_deg: float = 7.0
    max_command_accel_m_s2: float = 6.0

    # Reference mission
    cruise_speed_m_s: float = 20.0
    climb_speed_m_s: float = 2.5
    descent_speed_m_s: float = 1.8
    transition_duration_s: float = 8.0
    transition_back_duration_s: float = 14.0
    takeoff_duration_s: float = 5.0
    landing_duration_s: float = 14.0
    default_distance_m: float = 500.0
    simulation_dt_s: float = 0.02

    def validate(self) -> None:
        positive = [
            "mass_kg", "wing_area_m2", "wingspan_m", "max_thrust_n",
            "total_prop_disk_area_m2", "air_density_kg_m3", "gravity_m_s2",
            "pitch_inertia_kg_m2", "battery_capacity_wh", "simulation_dt_s",
            "cruise_speed_m_s", "transition_duration_s", "transition_back_duration_s", "takeoff_duration_s",
            "landing_duration_s",
        ]
        for key in positive:
            if getattr(self, key) <= 0:
                raise ValueError(f"{key} must be positive")
        if not 0 < self.oswald_efficiency <= 1:
            raise ValueError("oswald_efficiency must be in (0, 1]")
        if not 0 < self.motor_efficiency <= 1:
            raise ValueError("motor_efficiency must be in (0, 1]")
        if not 0 < self.propulsive_efficiency <= 1:
            raise ValueError("propulsive_efficiency must be in (0, 1]")
        if self.cl_max <= 0 or self.cl_alpha_per_rad <= 0:
            raise ValueError("Lift parameters must be positive")
        if self.min_pitch_deg >= self.max_pitch_deg:
            raise ValueError("min_pitch_deg must be less than max_pitch_deg")

    def to_dict(self) -> dict:
        return asdict(self)


DEFAULTS = VTOLParameters()
DEFAULTS.validate()
