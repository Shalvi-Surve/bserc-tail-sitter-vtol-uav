"""Time-domain simulation and result export for the tail-sitter VTOL model."""
from __future__ import annotations
import json
import math
from pathlib import Path
import pandas as pd
from .parameters import VTOLParameters, DEFAULTS
from .flight_states import FlightState
from .transition_model import reference_at, MissionSchedule
from .control_model import controller_commands
from .dynamics_model import state_derivatives, electrical_power_for_thrust


def run_simulation(distance_m: float = None, dt_s: float = None,
                   p: VTOLParameters = DEFAULTS, max_duration_s: float = 240.0) -> pd.DataFrame:
    p.validate()
    distance_m = p.default_distance_m if distance_m is None else float(distance_m)
    dt_s = p.simulation_dt_s if dt_s is None else float(dt_s)
    if distance_m <= 0 or dt_s <= 0:
        raise ValueError("distance_m and dt_s must be positive")
    schedule = MissionSchedule.from_parameters(distance_m, p)
    duration = min(schedule.total_duration_s, max_duration_s)
    state = FlightState(battery_energy_wh=p.battery_capacity_wh)
    rows = []
    previous_ref = None
    time_s = 0.0

    while time_s <= duration + 1e-9:
        ref0 = reference_at(time_s, distance_m, p)
        ref1 = reference_at(min(time_s + dt_s, schedule.total_duration_s), distance_m, p)
        ref = type(ref0)(ref0.phase, ref0.vx_m_s, ref0.vz_m_s, ref0.pitch_rad,
                         (ref1.vx_m_s - ref0.vx_m_s) / dt_s,
                         (ref1.vz_m_s - ref0.vz_m_s) / dt_s, ref0.progress,
                         ref0.target_altitude_m)
        command = controller_commands(state, ref, p)
        derivatives = state_derivatives(state, command["thrust_n"], command["pitch_moment_nm"], p)
        propulsion = electrical_power_for_thrust(command["thrust_n"], state.speed_m_s, p)
        power = propulsion.electrical_power_w
        energy_used_wh = power * dt_s / 3600.0
        battery_remaining = max(0.0, state.battery_energy_wh - energy_used_wh)

        rows.append({
            "time_s": state.time_s, "phase": ref.phase,
            "x_m": state.x_m, "altitude_m": state.z_m,
            "vx_m_s": state.vx_m_s, "vz_m_s": state.vz_m_s,
            "speed_m_s": state.speed_m_s,
            "pitch_deg": math.degrees(state.pitch_rad),
            "pitch_rate_deg_s": math.degrees(state.pitch_rate_rad_s),
            "reference_vx_m_s": ref.vx_m_s, "reference_vz_m_s": ref.vz_m_s,
            "reference_pitch_deg": math.degrees(ref.pitch_rad),
            "thrust_n": command["thrust_n"], "requested_thrust_n": command["requested_thrust_n"],
            "power_w": power, "induced_power_w": propulsion.induced_power_w,
            "propulsive_power_w": propulsion.propulsive_power_w,
            "power_limited": command["power_limited"],
            "angle_of_attack_deg": math.degrees(derivatives["aero"].angle_of_attack_rad),
            "lift_n": derivatives["aero"].lift_n, "drag_n": derivatives["aero"].drag_n,
            "cl": derivatives["aero"].cl, "cd": derivatives["aero"].cd,
            "battery_used_wh": p.battery_capacity_wh - state.battery_energy_wh,
            "battery_remaining_wh": state.battery_energy_wh,
            "battery_soc_pct": 100.0 * state.battery_energy_wh / p.battery_capacity_wh,
        })

        # Semi-implicit Euler integration: update rates/velocities before positions.
        old_state = FlightState(**state.__dict__)
        state.vx_m_s += derivatives["ax_m_s2"] * dt_s
        state.vz_m_s += derivatives["az_m_s2"] * dt_s
        state.pitch_rate_rad_s += derivatives["pitch_accel_rad_s2"] * dt_s
        max_q = math.radians(p.max_pitch_rate_deg_s)
        state.pitch_rate_rad_s = max(-max_q, min(max_q, state.pitch_rate_rad_s))
        state.pitch_rad += state.pitch_rate_rad_s * dt_s
        state.pitch_rad = max(math.radians(p.min_pitch_deg),
                              min(math.radians(p.max_pitch_deg), state.pitch_rad))
        state.x_m += state.vx_m_s * dt_s
        state.z_m += state.vz_m_s * dt_s
        state.battery_energy_wh = battery_remaining
        state.time_s += dt_s
        time_s += dt_s

        # Stop the numerical trajectory at first ground contact. Preserve the
        # interpolated contact velocities so the report can assess touchdown.
        if ref.phase == "Vertical landing" and old_state.z_m > 0.0 and state.z_m <= 0.0:
            fraction = old_state.z_m / (old_state.z_m - state.z_m)
            state.x_m = old_state.x_m + fraction * (state.x_m - old_state.x_m)
            state.vx_m_s = old_state.vx_m_s + fraction * (state.vx_m_s - old_state.vx_m_s)
            state.vz_m_s = old_state.vz_m_s + fraction * (state.vz_m_s - old_state.vz_m_s)
            state.pitch_rad = old_state.pitch_rad + fraction * (state.pitch_rad - old_state.pitch_rad)
            state.pitch_rate_rad_s = old_state.pitch_rate_rad_s + fraction * (state.pitch_rate_rad_s - old_state.pitch_rate_rad_s)
            state.battery_energy_wh = old_state.battery_energy_wh + fraction * (battery_remaining - old_state.battery_energy_wh)
            state.time_s = old_state.time_s + fraction * dt_s
            state.z_m = 0.0
            touchdown_row = dict(rows[-1])
            touchdown_row.update({
                "time_s": state.time_s, "phase": "Touchdown",
                "x_m": state.x_m, "altitude_m": 0.0,
                "vx_m_s": state.vx_m_s, "vz_m_s": state.vz_m_s,
                "speed_m_s": state.speed_m_s,
                "pitch_deg": math.degrees(state.pitch_rad),
                "pitch_rate_deg_s": math.degrees(state.pitch_rate_rad_s),
                "battery_used_wh": p.battery_capacity_wh - state.battery_energy_wh,
                "battery_remaining_wh": state.battery_energy_wh,
                "battery_soc_pct": 100.0 * state.battery_energy_wh / p.battery_capacity_wh,
            })
            rows.append(touchdown_row)
            break

        if state.battery_energy_wh <= 0:
            break

    return pd.DataFrame(rows)


def summarize_results(data: pd.DataFrame, p: VTOLParameters = DEFAULTS,
                      distance_m: float = None) -> dict:
    if data.empty:
        raise ValueError("Simulation returned no data")
    final = data.iloc[-1]
    power_peak = float(data["power_w"].max())
    used = float(data["battery_used_wh"].max())
    soc = float(final["battery_soc_pct"])
    return {
        "mission_distance_command_m": float(p.default_distance_m if distance_m is None else distance_m),
        "simulation_duration_s": float(final["time_s"]),
        "maximum_horizontal_position_m": float(data["x_m"].max()),
        "maximum_altitude_m": float(data["altitude_m"].max()),
        "final_altitude_m": float(final["altitude_m"]),
        "final_horizontal_speed_m_s": float(final["vx_m_s"]),
        "final_vertical_speed_m_s": float(final["vz_m_s"]),
        "touchdown_detected": bool((data["phase"] == "Touchdown").any()),
        "minimum_altitude_m": float(data["altitude_m"].min()),
        "maximum_speed_m_s": float(data["speed_m_s"].max()),
        "maximum_pitch_deg": float(data["pitch_deg"].max()),
        "minimum_pitch_deg": float(data["pitch_deg"].min()),
        "peak_electrical_power_w": power_peak,
        "maximum_thrust_n": float(data["thrust_n"].max()),
        "battery_energy_used_wh": used,
        "battery_energy_remaining_wh": float(final["battery_remaining_wh"]),
        "battery_state_of_charge_pct": soc,
        "power_limit_exceeded_steps": int(data["power_limited"].sum()),
        "battery_depleted": bool(soc <= 0.0),
        "reference_battery_capacity_wh": p.battery_capacity_wh,
        "model_status": "Conceptual 2D simulation; not flight-validated",
    }


def export_results(data: pd.DataFrame, summary: dict, output_root: str | Path = "results") -> None:
    root = Path(output_root)
    (root / "trajectories").mkdir(parents=True, exist_ok=True)
    (root / "simulation").mkdir(parents=True, exist_ok=True)
    data.to_csv(root / "trajectories" / "vtol_mission_timeseries.csv", index=False)
    with (root / "simulation" / "mission_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
