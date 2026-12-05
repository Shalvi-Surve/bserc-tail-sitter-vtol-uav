"""Static engineering plots generated from simulation time-series data."""
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd


def save_plots(data: pd.DataFrame, output_dir: str | Path = "results/plots") -> list[Path]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = []

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(data["x_m"], data["altitude_m"], linewidth=2)
    ax.set(title="Planar Mission Trajectory", xlabel="Horizontal position (m)", ylabel="Altitude (m)")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    path = out / "mission_trajectory.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    paths.append(path)

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(data["time_s"], data["pitch_deg"], label="Actual pitch")
    ax.plot(data["time_s"], data["reference_pitch_deg"], linestyle="--", label="Nominal reference pitch")
    ax.set(title="Tail-Sitter Attitude Transition", xlabel="Time (s)", ylabel="Pitch angle (deg)")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    path = out / "pitch_transition.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    paths.append(path)

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(data["time_s"], data["vx_m_s"], label="Actual horizontal speed")
    ax.plot(data["time_s"], data["reference_vx_m_s"], linestyle="--", label="Reference horizontal speed")
    ax.plot(data["time_s"], data["vz_m_s"], label="Actual vertical speed")
    ax.plot(data["time_s"], data["reference_vz_m_s"], linestyle="--", label="Reference vertical speed")
    ax.set(title="Velocity Tracking", xlabel="Time (s)", ylabel="Velocity (m/s)")
    ax.legend(ncol=2)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    path = out / "velocity_tracking.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    paths.append(path)

    fig, ax1 = plt.subplots(figsize=(9, 5))
    ax1.plot(data["time_s"], data["power_w"] / 1000.0, label="Electrical power")
    ax1.set(title="Propulsion Power and Battery State", xlabel="Time (s)", ylabel="Electrical power (kW)")
    ax1.grid(True, alpha=0.3)
    ax2 = ax1.twinx()
    ax2.plot(data["time_s"], data["battery_soc_pct"], linestyle="--", label="Battery SoC")
    ax2.set_ylabel("Battery state of charge (%)")
    lines = ax1.get_lines() + ax2.get_lines()
    ax1.legend(lines, [line.get_label() for line in lines], loc="best")
    fig.tight_layout()
    path = out / "power_battery.png"
    fig.savefig(path, dpi=180)
    plt.close(fig)
    paths.append(path)
    return paths
