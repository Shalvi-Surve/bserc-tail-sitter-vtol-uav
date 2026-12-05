"""Command-line entry point for the conceptual tail-sitter VTOL simulation."""
import argparse
from pathlib import Path
from .parameters import DEFAULTS
from .simulation import run_simulation, summarize_results, export_results
from .visualization import save_plots


def main() -> None:
    parser = argparse.ArgumentParser(description="AEROTILT conceptual tail-sitter VTOL mission simulator")
    parser.add_argument("--distance-m", type=float, default=DEFAULTS.default_distance_m,
                        help="Commanded cruise distance in metres (default: %(default)s)")
    parser.add_argument("--cruise-speed", type=float, default=DEFAULTS.cruise_speed_m_s,
                        help="Cruise speed in m/s")
    parser.add_argument("--dt", type=float, default=DEFAULTS.simulation_dt_s,
                        help="Simulation time step in seconds")
    parser.add_argument("--output", default="results", help="Output directory")
    args = parser.parse_args()

    # Keep a local parameter instance so CLI options do not mutate global defaults.
    from dataclasses import replace
    params = replace(DEFAULTS, cruise_speed_m_s=args.cruise_speed, simulation_dt_s=args.dt)
    data = run_simulation(args.distance_m, args.dt, params)
    summary = summarize_results(data, params, args.distance_m)
    export_results(data, summary, args.output)
    plot_paths = save_plots(data, Path(args.output) / "plots")

    print("\nAEROTILT — TAIL-SITTER VTOL MISSION SUMMARY")
    print("=" * 48)
    for key, value in summary.items():
        print(f"{key.replace('_', ' ').title():38s}: {value}")
    print(f"\nTime series: {Path(args.output) / 'trajectories' / 'vtol_mission_timeseries.csv'}")
    print(f"Summary:     {Path(args.output) / 'simulation' / 'mission_summary.json'}")
    print(f"Plots:       {len(plot_paths)} figures saved under {Path(args.output) / 'plots'}")


if __name__ == "__main__":
    main()
