import math
from dataclasses import replace
import pandas as pd
import pytest

from src.parameters import DEFAULTS
from src.flight_states import FlightState
from src.dynamics_model import wrap_angle, aerodynamic_forces, electrical_power_for_thrust, thrust_limit_for_power
from src.transition_model import MissionSchedule, reference_at
from src.simulation import run_simulation, summarize_results


def test_parameter_validation_rejects_invalid_mass():
    with pytest.raises(ValueError):
        replace(DEFAULTS, mass_kg=0).validate()


def test_angle_wrapping_stays_in_range():
    value = wrap_angle(5 * math.pi)
    assert -math.pi <= value <= math.pi


def test_hover_aerodynamics_are_zero_at_zero_speed():
    state = FlightState()
    forces = aerodynamic_forces(state, DEFAULTS)
    assert forces.lift_n == 0
    assert forces.drag_n == 0


def test_drag_is_nonnegative_in_forward_flight():
    state = FlightState(vx_m_s=15.0, pitch_rad=math.radians(5))
    forces = aerodynamic_forces(state, DEFAULTS)
    assert forces.drag_n >= 0
    assert forces.cd > 0


def test_propulsion_power_increases_with_thrust():
    low = electrical_power_for_thrust(25, 10, DEFAULTS).electrical_power_w
    high = electrical_power_for_thrust(50, 10, DEFAULTS).electrical_power_w
    assert high > low > 0


def test_thrust_is_limited_by_power_and_maximum_thrust():
    thrust = thrust_limit_for_power(1000, 30, DEFAULTS)
    assert 0 <= thrust <= DEFAULTS.max_thrust_n
    assert electrical_power_for_thrust(thrust, 30, DEFAULTS).electrical_power_w <= DEFAULTS.max_electrical_power_w + 1e-5


def test_mission_schedule_has_expected_phase_order_and_duration():
    schedule = MissionSchedule.from_parameters(400, DEFAULTS)
    assert schedule.total_duration_s > 0
    assert schedule.cruise_s == pytest.approx(20.0)
    assert reference_at(0, 400, DEFAULTS).phase == "Vertical take-off"


def test_transition_reference_changes_from_vertical_to_forward():
    distance = 400
    schedule = MissionSchedule.from_parameters(distance, DEFAULTS)
    start = reference_at(schedule.takeoff_s + 0.01, distance, DEFAULTS)
    end = reference_at(schedule.takeoff_s + schedule.transition_out_s, distance, DEFAULTS)
    assert end.vx_m_s > start.vx_m_s
    assert start.pitch_rad > end.pitch_rad


def test_simulation_produces_finite_results_and_summary():
    data = run_simulation(distance_m=100, dt_s=0.05, p=DEFAULTS)
    assert isinstance(data, pd.DataFrame)
    assert len(data) > 10
    numeric = data.select_dtypes(include="number")
    assert numeric.notna().all().all()
    summary = summarize_results(data, DEFAULTS, 100)
    assert summary["peak_electrical_power_w"] >= 0
    assert 0 <= summary["battery_state_of_charge_pct"] <= 100


def test_simulation_respects_pitch_and_thrust_limits():
    data = run_simulation(distance_m=80, dt_s=0.05, p=DEFAULTS)
    assert data["thrust_n"].max() <= DEFAULTS.max_thrust_n + 1e-8
    assert data["pitch_deg"].between(DEFAULTS.min_pitch_deg - 1e-6,
                                     DEFAULTS.max_pitch_deg + 1e-6).all()


def test_landing_phase_stops_at_ground_contact_without_negative_altitude():
    data = run_simulation(distance_m=100, dt_s=0.05, p=DEFAULTS)
    summary = summarize_results(data, DEFAULTS, 100)
    assert summary["touchdown_detected"] is True
    assert data["altitude_m"].min() >= 0.0
    assert data.iloc[-1]["phase"] == "Touchdown"
