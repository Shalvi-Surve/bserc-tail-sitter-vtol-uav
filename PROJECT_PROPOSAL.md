# Project Proposal

## Design and Simulation of a Tail-Sitting VTOL UAV with Autonomous Hover-to-Cruise Transition

### Project overview

This project develops an educational computational demonstrator for a tail-sitting vertical take-off and landing (VTOL) unmanned aerial vehicle. The proposed model explores the transition between an upright hover/take-off configuration and a near-horizontal forward-flight configuration, followed by a reverse transition and vertical landing.

### Objectives

- Create an explicit, configurable parameter set for a conceptual tail-sitter UAV.
- Model simplified planar translational and pitch dynamics.
- Represent mission phases and a smooth hover-to-cruise reference transition.
- Estimate aerodynamic lift, drag, propulsion thrust, electrical power, and battery-energy use.
- Implement demonstrative velocity and attitude tracking control laws.
- Visualize the simulated transition and mission response through plots and a Streamlit dashboard.
- Validate software behaviour with automated unit tests while documenting the absence of physical validation.

### Scope

The initial implementation is limited to a two-dimensional longitudinal model with one pitch degree of freedom. It is intended to demonstrate modular simulation architecture, control-loop concepts, and transition visualisation. It is not a six-degree-of-freedom aircraft model, a validated design, or a flight-ready autonomous system.

### Methodology

1. Define illustrative vehicle, aerodynamic, propulsion, environment, and control parameters.
2. Generate a phase-based mission reference for vertical take-off, forward transition, cruise, reverse transition, and landing.
3. Estimate aerodynamic forces and propulsion power at each time step.
4. Apply velocity/altitude tracking and pitch-attitude control laws.
5. Integrate the equations of motion and battery-energy use.
6. Export time histories and summary metrics.
7. Inspect mission behaviour using static plots and an interactive Streamlit dashboard.
8. Run automated tests and document model assumptions and limitations.

### Expected outputs

- Modular Python source code.
- Command-line simulation.
- CSV mission time history and JSON summary.
- Engineering plots for trajectory, attitude, velocity, power, and battery state.
- Streamlit dashboard.
- Automated tests and technical documentation.

### Important qualification

All aircraft parameters and model relationships are illustrative. Any future claim about real-world transition feasibility, flight safety, stability, or performance would require higher-fidelity modelling, system identification, hardware testing, and appropriate flight validation.
