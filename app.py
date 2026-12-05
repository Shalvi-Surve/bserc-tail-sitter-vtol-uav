"""Streamlit dashboard for the conceptual AEROTILT tail-sitter VTOL simulator."""
from dataclasses import replace
import json

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from src.parameters import DEFAULTS
from src.simulation import run_simulation, summarize_results

st.set_page_config(
    page_title="AEROTILT | Tail-Sitter VTOL Mission Lab",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# The theme is also defined in .streamlit/config.toml. These styles provide
# consistent spacing and a restrained aerospace-style header.
st.markdown(
    """
    <style>
      :root {
        --aero-bg: #0a1220;
        --aero-panel: #111c2d;
        --aero-panel-2: #16243a;
        --aero-border: rgba(126, 164, 198, .20);
        --aero-text: #e7eef7;
        --aero-muted: #9fb2c8;
        --aero-cyan: #66d1e5;
        --aero-teal: #3b9eac;
        --aero-coral: #ef6268;
      }
      html, body, .stApp, [data-testid="stAppViewContainer"],
      [data-testid="stMain"], [data-testid="stMainBlockContainer"] {
        background-color: var(--aero-bg) !important;
        color: var(--aero-text) !important;
      }
      [data-testid="stHeader"] { background: rgba(10, 18, 32, .92) !important; }
      [data-testid="stToolbar"] { right: 1rem; }
      [data-testid="stMainBlockContainer"] {
        padding-top: 1.35rem; padding-bottom: 2.4rem; max-width: 1540px;
      }
      [data-testid="stSidebar"] > div {
        background: linear-gradient(180deg, #15243a 0%, #0e192a 58%, #0a1423 100%) !important;
        border-right: 1px solid rgba(111, 164, 197, .20);
      }
      [data-testid="stSidebar"] { color: var(--aero-text) !important; }
      [data-testid="stSidebar"] hr { border-color: var(--aero-border); }
      [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
      [data-testid="stSidebar"] label { color: #d9e5f2 !important; }
      .hero {
        padding: 1.45rem 1.7rem; border-radius: 17px;
        background: linear-gradient(112deg, #101b31 0%, #123c50 58%, #155467 100%);
        border: 1px solid #286078;
        box-shadow: 0 12px 34px rgba(0, 0, 0, .20);
        margin-bottom: 1.1rem; position: relative; overflow: hidden;
      }
      .hero:after {
        content: ""; position: absolute; inset: 0; pointer-events: none;
        background: repeating-linear-gradient(135deg, rgba(255,255,255,.018) 0 1px, transparent 1px 13px);
      }
      .hero-kicker { color:#83d9e8; font-size:.75rem; font-weight:800; letter-spacing:.16em; margin:0 0 .48rem 0; }
      .hero h1 { margin:0; color:#f4f8ff; font-size:1.9rem; line-height:1.2; font-weight:760; }
      .hero p { margin:.5rem 0 0; color:#c7d8e8; font-size:.98rem; }
      .section-kicker { color:#67cfe1; font-size:.73rem; font-weight:800; letter-spacing:.15em; margin-bottom:.18rem; }
      .muted-note { color:var(--aero-muted); font-size:.84rem; }
      h1, h2, h3, h4, p, label, li { color: var(--aero-text); }
      [data-testid="stCaptionContainer"] p { color:#9fb2c8 !important; }
      div[data-testid="stMetric"] {
        background: linear-gradient(145deg, #17263d 0%, #101b2c 100%);
        padding:.82rem .9rem; border:1px solid var(--aero-border); border-radius:13px;
        box-shadow: 0 5px 18px rgba(0,0,0,.14); min-height: 104px;
      }
      div[data-testid="stMetricLabel"] p { font-size:.82rem; color:#aebfd1 !important; }
      div[data-testid="stMetricValue"] { font-size:1.52rem; color:#f2f7fc !important; }
      div[data-testid="stMetricDelta"] { font-size:.78rem; }
      .stButton button[kind="primary"],
      [data-testid="stFormSubmitButton"] button {
        background: linear-gradient(100deg, #e95560, #f06c68) !important;
        color:#fff !important; border:1px solid #f27a76 !important;
        border-radius:10px !important; font-weight:700 !important;
        box-shadow:0 5px 16px rgba(226,78,90,.20);
      }
      .stButton button[kind="primary"]:hover {
        background:linear-gradient(100deg,#f06b70,#f27d72) !important;
        border-color:#ffaaa0 !important;
      }
      .stDownloadButton button {
        width:100%; background:#14243a !important; color:#dceaf7 !important;
        border:1px solid #29445e !important; border-radius:9px !important;
      }
      .stDownloadButton button:hover { border-color:#66c9dc !important; color:#fff !important; }
      [data-testid="stExpander"] {
        background:#101b2b; border:1px solid var(--aero-border); border-radius:11px;
      }
      [data-testid="stAlert"] { border-radius:11px; }
      [data-testid="stDataFrame"] {
        border:1px solid var(--aero-border); border-radius:10px; overflow:hidden;
      }
      [data-baseweb="select"] > div, [data-baseweb="slider"] { color:var(--aero-text); }
      hr { border-color:rgba(126,164,198,.19) !important; }
      .stPlotlyChart {
        background:linear-gradient(145deg, rgba(19,31,49,.72), rgba(12,21,35,.72));
        border:1px solid rgba(104,148,181,.13); border-radius:12px;
        padding:.18rem;
      }
      @media (max-width: 900px) {
        .hero { padding:1.15rem 1.2rem; }
        .hero h1 { font-size:1.55rem; }
      }
    </style>
    <div class="hero">
      <p class="hero-kicker">BSERC · DEF-SPACE AUTUMN INTERNSHIP 2026</p>
      <h1>AEROTILT | Tail-Sitter VTOL Mission Lab</h1>
      <p>Conceptual hover-to-cruise transition, planar flight dynamics, control response and battery-energy analysis</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Mission configuration")
    distance = st.slider(
        "Cruise segment distance (m)", 100, 1500,
        int(DEFAULTS.default_distance_m), 50,
        help="Distance assigned to the constant-speed cruise phase. Transition travel is additional.",
    )
    speed = st.slider(
        "Cruise speed (m/s)", 10.0, 30.0,
        float(DEFAULTS.cruise_speed_m_s), 1.0,
    )
    dt = st.select_slider(
        "Simulation time step (s)",
        options=[0.01, 0.02, 0.05, 0.1],
        value=0.02,
        help="Smaller steps increase time resolution and computation.",
    )
    run = st.button("Run mission simulation", type="primary", width="stretch")
    st.divider()
    st.caption("Illustrative reference vehicle")
    st.write(f"Mass: **{DEFAULTS.mass_kg:.1f} kg**")
    st.write(f"Wing area: **{DEFAULTS.wing_area_m2:.2f} m²**")
    st.write(f"Maximum thrust: **{DEFAULTS.max_thrust_n:.1f} N**")
    st.write(f"Electrical power limit: **{DEFAULTS.max_electrical_power_w / 1000:.2f} kW**")
    st.write(f"Battery capacity: **{DEFAULTS.battery_capacity_wh:.0f} Wh**")
    st.caption("All reference values are illustrative model assumptions, not aircraft specifications.")


@st.cache_data(show_spinner=False)
def simulate(distance_m: float, cruise_speed: float, dt_s: float):
    params = replace(
        DEFAULTS,
        cruise_speed_m_s=cruise_speed,
        simulation_dt_s=dt_s,
    )
    frame = run_simulation(distance_m=distance_m, dt_s=dt_s, p=params)
    summary = summarize_results(frame, params, distance_m)
    return frame, summary


if "run_data" not in st.session_state:
    st.session_state.run_data = None
if run or st.session_state.run_data is None:
    with st.spinner("Simulating transition and mission profile..."):
        st.session_state.run_data = simulate(float(distance), float(speed), float(dt))

data, summary = st.session_state.run_data

st.caption("CONCEPTUAL SIMULATION  ·  2D LONGITUDINAL MODEL  ·  NOT FLIGHT-VALIDATED")

# Mission headline metrics.
metric_cols = st.columns(5)
metric_cols[0].metric("Mission duration", f"{summary['simulation_duration_s']:.1f} s")
metric_cols[1].metric("Maximum altitude", f"{summary['maximum_altitude_m']:.1f} m")
metric_cols[2].metric("Peak speed", f"{summary['maximum_speed_m_s']:.1f} m/s")
metric_cols[3].metric("Peak electrical power", f"{summary['peak_electrical_power_w'] / 1000:.2f} kW")
metric_cols[4].metric("Battery energy used", f"{summary['battery_energy_used_wh']:.1f} Wh")

st.caption(
    f"Cruise segment command: **{summary['mission_distance_command_m']:.0f} m**  ·  "
    f"Maximum simulated horizontal position: **{summary['maximum_horizontal_position_m']:.1f} m**. "
    "The latter also includes travel during the transition phases."
)

# Ground contact is intentionally not presented as a green success state:
# this model does not define or validate a safe touchdown envelope.
if summary["touchdown_detected"]:
    st.info(
        "**Ground contact detected in the simulation.** Modelled contact velocity: "
        f"{summary['final_horizontal_speed_m_s']:.2f} m/s horizontal and "
        f"{summary['final_vertical_speed_m_s']:.2f} m/s vertical. "
        "This is a simulation endpoint only; it does not establish a safe landing."
    )
else:
    st.warning(
        "Ground contact was not reached within the simulated mission. "
        "Review the final state and mission assumptions."
    )

if summary["power_limit_exceeded_steps"] > 0:
    st.warning(
        f"Propulsion constraints were active for {summary['power_limit_exceeded_steps']} "
        "simulation steps. Requested thrust was constrained by the modelled limits."
    )
else:
    st.info("No simulation step exceeded the configured thrust/electrical-power constraints.")

st.divider()
st.markdown('<p class="section-kicker">01 / FLIGHT PROFILE</p>', unsafe_allow_html=True)
st.subheader("Mission trajectory and attitude")
left, right = st.columns(2)

plot_template = "plotly_dark"
plot_config = {"displaylogo": False, "responsive": True}


def apply_aerotilt_plot_theme(fig):
    """Apply a consistent deep-navy aerospace palette to Plotly figures."""
    fig.update_layout(
        template=plot_template,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#0e1929",
        font=dict(family="Arial, sans-serif", color="#dce8f5", size=12),
        title_font=dict(color="#f0f6fc", size=15),
        legend=dict(font=dict(color="#c8d7e6")),
    )
    fig.update_xaxes(
        gridcolor="rgba(139,169,196,.15)",
        zerolinecolor="rgba(139,169,196,.25)",
        linecolor="rgba(139,169,196,.25)",
        tickfont=dict(color="#aebfd1"),
        title_font=dict(color="#d6e3ef"),
    )
    fig.update_yaxes(
        gridcolor="rgba(139,169,196,.15)",
        zerolinecolor="rgba(139,169,196,.25)",
        linecolor="rgba(139,169,196,.25)",
        tickfont=dict(color="#aebfd1"),
        title_font=dict(color="#d6e3ef"),
    )
    return fig

with left:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=data["x_m"], y=data["altitude_m"], mode="lines",
        name="Simulated trajectory", line=dict(width=2.5, color="#55c4e8"),
    ))
    fig.update_layout(
        template=plot_template, title="Planar mission trajectory",
        xaxis_title="Horizontal position (m)", yaxis_title="Altitude (m)",
        height=350, margin=dict(l=12, r=12, t=55, b=12),
    )
    apply_aerotilt_plot_theme(fig)
    st.plotly_chart(fig, width="stretch", config=plot_config)

with right:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=data["time_s"], y=data["pitch_deg"], name="Actual pitch",
        line=dict(width=2, color="#55c4e8"),
    ))
    fig.add_trace(go.Scatter(
        x=data["time_s"], y=data["reference_pitch_deg"], name="Reference pitch",
        line=dict(width=2, dash="dash", color="#f4b860"),
    ))
    fig.update_layout(
        template=plot_template, title="Hover-to-cruise attitude transition",
        xaxis_title="Mission elapsed time (s)", yaxis_title="Pitch angle (deg)",
        xaxis=dict(range=[0, float(data["time_s"].max())]),
        height=350, margin=dict(l=12, r=12, t=55, b=12),
        legend=dict(orientation="h", y=-0.24),
    )
    apply_aerotilt_plot_theme(fig)
    st.plotly_chart(fig, width="stretch", config=plot_config)

st.markdown('<p class="section-kicker">02 / CONTROL RESPONSE</p>', unsafe_allow_html=True)
st.subheader("Velocity tracking")
fig = make_subplots(
    rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.16,
    subplot_titles=("Horizontal velocity", "Vertical velocity"),
)
fig.add_trace(go.Scatter(x=data["time_s"], y=data["vx_m_s"], name="Actual horizontal speed", line=dict(color="#55c4e8", width=2)), row=1, col=1)
fig.add_trace(go.Scatter(x=data["time_s"], y=data["reference_vx_m_s"], name="Reference horizontal speed", line=dict(color="#f4b860", dash="dash", width=2)), row=1, col=1)
fig.add_trace(go.Scatter(x=data["time_s"], y=data["vz_m_s"], name="Actual vertical speed", line=dict(color="#71d6a4", width=2)), row=2, col=1)
fig.add_trace(go.Scatter(x=data["time_s"], y=data["reference_vz_m_s"], name="Reference vertical speed", line=dict(color="#f4b860", dash="dash", width=2)), row=2, col=1)
fig.update_xaxes(title_text="Mission elapsed time (s)", range=[0, float(data["time_s"].max())], row=2, col=1)
fig.update_yaxes(title_text="Horizontal speed (m/s)", row=1, col=1)
fig.update_yaxes(title_text="Vertical speed (m/s)", row=2, col=1)
fig.update_layout(
    template=plot_template, height=520, margin=dict(l=12, r=12, t=55, b=12),
    legend=dict(orientation="h", y=-0.12),
)
apply_aerotilt_plot_theme(fig)
st.plotly_chart(fig, width="stretch", config=plot_config)

st.markdown('<p class="section-kicker">03 / PROPULSION & ENERGY</p>', unsafe_allow_html=True)
st.subheader("Power demand and battery state")
left, right = st.columns(2)
with left:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=data["time_s"], y=data["power_w"] / 1000,
        name="Electrical power", line=dict(color="#55c4e8", width=2),
    ))
    fig.add_hline(
        y=DEFAULTS.max_electrical_power_w / 1000,
        line_dash="dash", line_color="#f4b860",
        annotation_text="Configured power limit",
    )
    fig.update_layout(
        template=plot_template, title="Propulsion electrical power",
        xaxis_title="Mission elapsed time (s)", yaxis_title="Electrical power (kW)",
        xaxis=dict(range=[0, float(data["time_s"].max())]),
        height=330, margin=dict(l=12, r=12, t=55, b=12),
    )
    apply_aerotilt_plot_theme(fig)
    st.plotly_chart(fig, width="stretch", config=plot_config)
with right:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=data["time_s"], y=data["battery_soc_pct"],
        name="Battery state of charge", line=dict(color="#71d6a4", width=2.5),
        fill="tozeroy", fillcolor="rgba(113,214,164,0.10)",
    ))
    min_soc = float(data["battery_soc_pct"].min())
    # Keep the full scale when the battery is substantially depleted. For a
    # shallow drop, zoom the axis modestly and disclose the displayed range.
    soc_floor = max(0.0, min(100.0, min_soc - 1.0)) if min_soc >= 95 else 0.0
    fig.update_layout(
        template=plot_template, title="Battery state-of-charge estimate",
        xaxis_title="Mission elapsed time (s)", yaxis_title="Remaining charge (%)",
        xaxis=dict(range=[0, float(data["time_s"].max())]),
        yaxis=dict(range=[soc_floor, 100]),
        height=330, margin=dict(l=12, r=12, t=55, b=12),
    )
    apply_aerotilt_plot_theme(fig)
    st.plotly_chart(fig, width="stretch", config=plot_config)
    if soc_floor > 0:
        st.caption(f"Battery chart uses a zoomed vertical range ({soc_floor:.1f}–100%) to make the small change visible.")
    st.metric("Estimated battery remaining", f"{summary['battery_state_of_charge_pct']:.2f}%")

st.divider()
st.markdown('<p class="section-kicker">04 / DATA & EXPORT</p>', unsafe_allow_html=True)
st.subheader("Mission time-series data")
with st.expander("Inspect rounded time-series preview", expanded=False):
    max_preview_rows = 200
    stride = max(1, len(data) // max_preview_rows)
    preview = data.iloc[::stride].copy()
    if not preview.empty and preview.index[-1] != data.index[-1]:
        preview = pd.concat([preview, data.tail(1)])
    for column in preview.select_dtypes(include="number").columns:
        preview[column] = preview[column].round(3)
    st.caption(
        f"Showing {len(preview):,} sampled rows from {len(data):,} simulation records. "
        "Values are rounded for readability; the CSV download retains full precision."
    )
    st.dataframe(preview, width="stretch", height=330, hide_index=True)

csv_bytes = data.to_csv(index=False, float_format="%.8f").encode("utf-8")
summary_bytes = json.dumps(summary, indent=2).encode("utf-8")
download_cols = st.columns(2)
with download_cols[0]:
    st.download_button(
        "Download full-resolution mission CSV", csv_bytes,
        file_name="vtol_mission_timeseries.csv", mime="text/csv",
        width="stretch",
    )
with download_cols[1]:
    st.download_button(
        "Download mission summary JSON", summary_bytes,
        file_name="vtol_mission_summary.json", mime="application/json",
        width="stretch",
    )

st.divider()
st.markdown('<p class="section-kicker">MODEL TRANSPARENCY</p>', unsafe_allow_html=True)
st.markdown(
    "This is a conceptual 2D longitudinal simulation using simplified aerodynamic and propulsion relationships. "
    "It does not model 3D attitude, roll/yaw, propeller slipstream, motor/ESC dynamics, structural loads, wind, "
    "ground effect, actuator mixing, hardware, or a validated autonomous flight controller. "
    "The reference vehicle parameters are illustrative assumptions. The model is not suitable for flight planning, "
    "aircraft construction, operational decisions, or vehicle certification."
)
st.caption("AEROTILT · BSERC Def-Space Autumn Internship 2026 · Conceptual engineering demonstrator")
