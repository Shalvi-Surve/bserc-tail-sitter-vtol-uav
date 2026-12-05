"""Planar translational, rotational, aerodynamic, and propulsion dynamics."""
from dataclasses import dataclass
import math
from .flight_states import FlightState
from .parameters import VTOLParameters, DEFAULTS


def wrap_angle(angle_rad: float) -> float:
    """Wrap an angle to [-pi, pi]."""
    return (angle_rad + math.pi) % (2.0 * math.pi) - math.pi


@dataclass(frozen=True)
class AeroForces:
    lift_n: float
    drag_n: float
    lift_x_n: float
    lift_z_n: float
    drag_x_n: float
    drag_z_n: float
    angle_of_attack_rad: float
    cl: float
    cd: float


@dataclass(frozen=True)
class PropulsionEstimate:
    electrical_power_w: float
    induced_power_w: float
    propulsive_power_w: float
    thrust_limited_n: float


def aerodynamic_forces(state: FlightState, p: VTOLParameters = DEFAULTS) -> AeroForces:
    speed = state.speed_m_s
    if speed < 2.0:
        # Low-speed wing coefficients are not meaningful for this simplified model.
        return AeroForces(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, p.cd0)

    gamma = math.atan2(state.vz_m_s, state.vx_m_s)
    alpha = wrap_angle(state.pitch_rad - gamma)
    cl = max(-p.cl_max, min(p.cl_max, p.cl_alpha_per_rad * alpha))
    aspect_ratio = p.wingspan_m ** 2 / p.wing_area_m2
    induced_drag_factor = 1.0 / (math.pi * aspect_ratio * p.oswald_efficiency)
    crossflow_drag = p.high_alpha_drag_factor * (math.sin(alpha) ** 2)
    cd = p.cd0 + induced_drag_factor * cl * cl + crossflow_drag
    qbar = 0.5 * p.air_density_kg_m3 * speed * speed
    lift = qbar * p.wing_area_m2 * cl
    drag = qbar * p.wing_area_m2 * cd
    # Positive lift is normal to the velocity vector; drag opposes velocity.
    lift_x = -lift * math.sin(gamma)
    lift_z = lift * math.cos(gamma)
    drag_x = -drag * math.cos(gamma)
    drag_z = -drag * math.sin(gamma)
    return AeroForces(lift, drag, lift_x, lift_z, drag_x, drag_z, alpha, cl, cd)


def electrical_power_for_thrust(thrust_n: float, airspeed_m_s: float, p: VTOLParameters = DEFAULTS) -> PropulsionEstimate:
    thrust = max(0.0, min(p.max_thrust_n, thrust_n))
    if thrust <= 0:
        return PropulsionEstimate(0.0, 0.0, 0.0, 0.0)
    induced_velocity = math.sqrt(thrust / (2.0 * p.air_density_kg_m3 * p.total_prop_disk_area_m2))
    induced = thrust * induced_velocity
    propulsive = thrust * max(0.0, airspeed_m_s) / p.propulsive_efficiency
    electrical = (induced + propulsive) / p.motor_efficiency
    return PropulsionEstimate(electrical, induced / p.motor_efficiency,
                              propulsive / p.motor_efficiency, thrust)


def thrust_limit_for_power(requested_thrust_n: float, airspeed_m_s: float,
                           p: VTOLParameters = DEFAULTS) -> float:
    """Limit thrust by both maximum thrust and maximum electrical power."""
    upper = max(0.0, min(requested_thrust_n, p.max_thrust_n))
    if electrical_power_for_thrust(upper, airspeed_m_s, p).electrical_power_w <= p.max_electrical_power_w:
        return upper
    low, high = 0.0, upper
    for _ in range(45):
        mid = 0.5 * (low + high)
        if electrical_power_for_thrust(mid, airspeed_m_s, p).electrical_power_w <= p.max_electrical_power_w:
            low = mid
        else:
            high = mid
    return low


def state_derivatives(state: FlightState, thrust_n: float, pitch_moment_nm: float,
                      p: VTOLParameters = DEFAULTS) -> dict:
    aero = aerodynamic_forces(state, p)
    c, s = math.cos(state.pitch_rad), math.sin(state.pitch_rad)
    thrust_x, thrust_z = thrust_n * c, thrust_n * s
    ax = (thrust_x + aero.lift_x_n + aero.drag_x_n) / p.mass_kg
    az = (thrust_z + aero.lift_z_n + aero.drag_z_n) / p.mass_kg - p.gravity_m_s2
    pitch_accel = pitch_moment_nm / p.pitch_inertia_kg_m2
    power = electrical_power_for_thrust(thrust_n, state.speed_m_s, p).electrical_power_w
    return {"ax_m_s2": ax, "az_m_s2": az, "pitch_accel_rad_s2": pitch_accel,
            "electrical_power_w": power, "aero": aero}
