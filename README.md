# Tail-Sitter VTOL UAV — Hover-to-Cruise Transition Simulation

A modular Python simulation and Streamlit dashboard for exploring the conceptual flight dynamics, attitude transition, aerodynamic loading, propulsion demand, and battery-energy use of a tail-sitting VTOL UAV.

> **Model status:** This is an educational, two-dimensional longitudinal simulation built with illustrative parameters and simplified aerodynamic/propulsion relationships. It is not a validated aircraft model, flight controller, hardware-in-the-loop system, or operational flight-planning tool. Do not use its outputs to build, operate, or certify an aircraft.

## Project objectives

- Represent the vertical take-off, hover-to-cruise transition, forward cruise, cruise-to-hover transition, and vertical landing phases.
- Simulate planar translational and pitch dynamics.
- Estimate lift and drag using a simplified lift-curve and drag-polar model, including an illustrative high-angle cross-flow drag term.
- Model thrust generation with maximum-thrust and electrical-power constraints.
- Implement a reference-velocity controller and pitch-attitude tracking controller.
- Estimate propulsion electrical power and integrate battery energy consumption.
- Export mission time histories, summary metrics, and engineering plots.
- Provide an interactive Streamlit dashboard for changing cruise distance, cruise speed, and simulation time step.

## Implemented model at a glance

The simulation is a **2D longitudinal point-mass model with one pitch degree of freedom**. The world axes are horizontal position `x` and altitude `z`. The vehicle has translational velocities `vx` and `vz`, pitch angle, and pitch rate.

The mission is represented by a smooth, phase-based reference:

1. Vertical take-off
2. Hover-to-cruise transition
3. Cruise
4. Cruise-to-hover transition
5. Vertical landing / ground contact

The attitude reference is transitioned from an upright tail-sitter orientation toward a near-horizontal cruise orientation and back. An outer velocity/altitude tracking law requests acceleration; the thrust command is projected along the body axis. A pitch PD controller tracks the phase attitude reference.

## Project structure

```text
.
├── app.py
├── PROJECT_PROPOSAL.md
├── README.md
├── requirements.txt
├── pytest.ini
├── src/
│   ├── __init__.py
│   ├── parameters.py
│   ├── flight_states.py
│   ├── transition_model.py
│   ├── dynamics_model.py
│   ├── control_model.py
│   ├── simulation.py
│   ├── visualization.py
│   └── main.py
├── tests/
│   └── test_models.py
└── results/
    ├── plots/
    ├── simulation/
    └── trajectories/
```

## Reference parameter set

The values below are illustrative software assumptions defined in `src/parameters.py`. They are not measurements or specifications for a real aircraft.

| Parameter | Default | Unit |
|---|---:|---|
| Vehicle mass | 6.5 | kg |
| Wing area | 0.65 | m² |
| Wingspan | 2.0 | m |
| Maximum thrust | 95 | N |
| Total propeller disk area | 0.18 | m² |
| Maximum electrical power | 2,200 | W |
| Battery capacity | 700 | Wh |
| Cruise speed | 20 | m/s |
| Air density | 1.225 | kg/m³ |
| Simulation time step | 0.02 | s |
| Hover-to-cruise transition reference duration | 8 | s |
| Cruise-to-hover transition reference duration | 14 | s |

All parameters can be adjusted through `VTOLParameters` in `src/parameters.py`.

## Mathematical model

### Translational equations of motion

The planar translational model applies gravity, body-axis thrust, lift, and drag:

\[
 m\dot{v}_x = T\cos\theta + L_x + D_x
\]

\[
 m\dot{v}_z = T\sin\theta + L_z + D_z - mg
\]

where `m` is vehicle mass, `T` is thrust, `theta` is pitch angle, and `L` and `D` are aerodynamic lift and drag components resolved in the world axes.

### Pitch dynamics

The simplified rotational model is:

\[
 I_{yy}\dot{q}=M, \qquad \dot{\theta}=q
\]

where `Iyy` is pitch inertia, `M` is commanded pitch moment, and `q` is pitch rate.

### Aerodynamic approximation

For airspeed above a low-speed threshold, the model estimates angle of attack from the difference between body pitch and flight-path angle. Lift coefficient is linear in angle of attack and clipped to an illustrative maximum:

\[
 C_L = \operatorname{clip}(C_{L_\alpha}\alpha,-C_{L,\max},C_{L,\max})
\]

The drag coefficient combines a zero-lift term, an induced-drag approximation, and an empirical high-angle cross-flow term. This is deliberately simplified and must not be interpreted as a validated tail-sitter aerodynamic database.

### Propulsion and battery estimate

The power proxy combines a momentum-theory-inspired induced-power term with a propulsive-power term, then applies aggregate efficiencies. The thrust request is limited by both the configured maximum thrust and maximum electrical power. Battery energy is integrated over the simulation time step.

These relationships are described in the source code and should be treated as conceptual approximations, not a detailed propeller/motor/ESC model.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Shalvi-Surve/bserc-tail-sitter-vtol-uav.git
cd bserc-tail-sitter-vtol-uav
```

### 2. Create a virtual environment

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Run the simulation

Run the default mission:

```bash
python -m src.main
```

Run a custom cruise distance and time step:

```bash
python -m src.main --distance-m 800 --cruise-speed 22 --dt 0.02
```

The command generates:

- `results/trajectories/vtol_mission_timeseries.csv`
- `results/simulation/mission_summary.json`
- `results/plots/mission_trajectory.png`
- `results/plots/pitch_transition.png`
- `results/plots/velocity_tracking.png`
- `results/plots/power_battery.png`

## Launch the Streamlit dashboard

```bash
python -m streamlit run app.py
```

Open the local URL printed by Streamlit, normally `http://localhost:8501`.

The dashboard allows the user to select cruise distance, cruise speed, and simulation time step. It displays mission KPIs, planar trajectory, pitch transition, velocity tracking, propulsion power, battery state of charge, and downloadable CSV data.

## Run automated tests

```bash
python -m pytest -q
```

The current test suite checks parameter validation, angle wrapping, aerodynamic-force behaviour, propulsion power limits, mission reference behaviour, finite simulation outputs, and configured thrust/pitch limits. Passing software tests does **not** validate the physical accuracy of the model.

## Current model limitations

- Two-dimensional longitudinal dynamics only; no lateral motion, roll, or yaw.
- No six-degree-of-freedom rigid-body model.
- No detailed propeller blade-element or actuator-disk inflow model.
- No propeller slipstream/wing interaction or detailed powered-lift effects.
- Simplified lift curve, drag polar, and empirical high-angle drag approximation.
- No ground effect, wind, turbulence, gusts, or atmospheric variation.
- No battery voltage sag, thermal model, state-of-health model, or detailed ESC/motor dynamics.
- No structural loads, aeroelasticity, stability derivatives, or control-surface dynamics.
- No sensor models, state estimation, navigation, obstacle avoidance, or real-time autonomous guidance.
- No hardware integration, bench testing, wind-tunnel testing, or flight validation.
- The phase reference and controller are demonstrative and do not define a safe operational transition envelope.

The term **autonomous** in the project title refers to the intended application context. This implementation does not contain a complete autonomous flight stack.

## Internship context

Def-Space Autumn Internship 2026 — Bharat Space Education Research Centre (BSERC).

## Author

Shalvi Atul Surve  
GitHub: [Shalvi-Surve](https://github.com/Shalvi-Surve)  
Portfolio: [shalvi-portfolio.vercel.app](https://shalvi-portfolio.vercel.app/)
