"""Cascaded conceptual velocity-vector and attitude controller."""
import math
from .dynamics_model import aerodynamic_forces, thrust_limit_for_power
from .flight_states import FlightState, FlightReference
from .parameters import VTOLParameters, DEFAULTS


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def controller_commands(state: FlightState, reference: FlightReference,
                        p: VTOLParameters = DEFAULTS) -> dict:
    """Compute desired thrust vector and limited pitch moment.

    The outer loop requests acceleration from velocity tracking. The desired
    thrust vector compensates for estimated aerodynamic forces and gravity.
    The inner loop tracks its direction with a rate-limited PD attitude controller.
    """
    ax_cmd = clamp(reference.ax_m_s2 + p.velocity_kp * (reference.vx_m_s - state.vx_m_s),
                   -p.max_command_accel_m_s2, p.max_command_accel_m_s2)
    az_cmd = clamp(reference.az_m_s2
                   + p.velocity_kp * (reference.vz_m_s - state.vz_m_s)
                   + p.altitude_kp * (reference.target_altitude_m - state.z_m),
                   -p.max_command_accel_m_s2, p.max_command_accel_m_s2)
    aero = aerodynamic_forces(state, p)
    required_x = p.mass_kg * ax_cmd - aero.lift_x_n - aero.drag_x_n
    required_z = p.mass_kg * (az_cmd + p.gravity_m_s2) - aero.lift_z_n - aero.drag_z_n
    # The mission transition schedule supplies the nominal tail-sitter attitude
    # corridor. The controller projects the requested force onto that body axis;
    # the unachievable cross-axis component is an explicit limitation of this
    # simplified single-thrust-axis model.
    altitude_error = reference.target_altitude_m - state.z_m
    pitch_correction_deg = clamp(
        altitude_error * p.altitude_pitch_gain_deg_per_m,
        -p.max_altitude_pitch_correction_deg,
        p.max_altitude_pitch_correction_deg,
    ) if state.speed_m_s >= 2.0 else 0.0
    desired_pitch = clamp(reference.pitch_rad + math.radians(pitch_correction_deg),
                          math.radians(p.min_pitch_deg), math.radians(p.max_pitch_deg))
    body_x, body_z = math.cos(state.pitch_rad), math.sin(state.pitch_rad)
    desired_thrust = max(0.0, required_x * body_x + required_z * body_z)

    q_des = clamp(4.0 * (desired_pitch - state.pitch_rad),
                  -math.radians(p.max_pitch_rate_deg_s), math.radians(p.max_pitch_rate_deg_s))
    pitch_moment = p.pitch_inertia_kg_m2 * (
        p.attitude_kp * (desired_pitch - state.pitch_rad) + p.attitude_kd * (q_des - state.pitch_rate_rad_s)
    )
    max_moment = p.pitch_inertia_kg_m2 * math.radians(p.max_pitch_accel_deg_s2)
    pitch_moment = clamp(pitch_moment, -max_moment, max_moment)

    thrust = thrust_limit_for_power(desired_thrust, state.speed_m_s, p)
    return {"thrust_n": thrust, "requested_thrust_n": desired_thrust,
            "desired_pitch_rad": desired_pitch, "pitch_moment_nm": pitch_moment,
            "ax_command_m_s2": ax_cmd, "az_command_m_s2": az_cmd,
            "power_limited": thrust + 1e-6 < min(desired_thrust, p.max_thrust_n)}
