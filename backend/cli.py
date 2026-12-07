from __future__ import annotations

import argparse
import json
from pathlib import Path

from .physics_engine import SimulationConfig, run_simulation


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Spacetime Lab magnetostatic + elastic-support + linearized-GR diagnostic.")
    parser.add_argument("--field-t", type=float, default=1.0, help="nominal magnetic-field peak in tesla")
    parser.add_argument("--sigma-m", type=float, default=0.25, help="Gaussian profile scale in metres")
    parser.add_argument("--impact-ratio", type=float, default=0.8, help="laser impact parameter divided by sigma")
    parser.add_argument("--grid", type=int, choices=[24, 32, 40, 48, 56, 64], default=40)
    parser.add_argument("--young-modulus", type=float, default=200.0e9, help="support-medium Young modulus in Pa")
    parser.add_argument("--poisson-ratio", type=float, default=0.30, help="support-medium Poisson ratio")
    parser.add_argument("--support-density", type=float, default=7800.0, help="support-medium mass density in kg/m^3")
    parser.add_argument("--output", type=Path, default=Path("results/engine_run.json"))
    args = parser.parse_args()

    result = run_simulation(SimulationConfig(
        peak_field_t=args.field_t,
        sigma_m=args.sigma_m,
        impact_ratio=args.impact_ratio,
        grid_size=args.grid,
        support_young_modulus_pa=args.young_modulus,
        support_poisson_ratio=args.poisson_ratio,
        support_mass_density_kg_m3=args.support_density,
    ))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result["physical_results"], indent=2))
    print(f"\nSaved complete result to: {args.output}")


if __name__ == "__main__":
    main()
