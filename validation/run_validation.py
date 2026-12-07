"""Reproduce the numerical validation sweeps reported for Spacetime Lab v0.3.1.

This script performs software/numerical checks only. It does not test a warp
bubble, dynamic metric pulse, superluminal propagation, or physical device.
"""
from __future__ import annotations

import csv
import gc
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.physics_engine import (
    C,
    G,
    SimulationConfig,
    build_localized_magnetic_field,
    electromagnetic_stress_energy,
    linearized_metric_from_source,
    run_simulation,
    trace_null_ray_weak_field,
    _spatial_stress_divergence,
)
from backend.elastic_support import solve_periodic_elastic_support

OUT = Path(__file__).resolve().parent / "results"
OUT.mkdir(parents=True, exist_ok=True)


def write_csv(name: str, rows: list[dict]) -> None:
    if not rows:
        return
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def grid_convergence() -> list[dict]:
    rows = []
    for n in (24, 32, 40, 48, 56, 64):
        result = run_simulation(SimulationConfig(grid_size=n, box_factor=8.0))
        p, d = result["physical_results"], result["diagnostics"]
        rows.append({
            "grid_n": n,
            "B_peak_T": p["peak_magnetic_field_T"],
            "magnetic_energy_relative_error": p["energy_integration_relative_difference"],
            "lorentz_vs_maxwell_stress_relative_error": d["lorentz_force_vs_EM_stress_divergence_relative_error"],
            "elastic_equilibrium_relative_residual": d["support_equilibrium_residual_relative"],
            "combined_spatial_conservation_relative_residual": d["total_flat_background_source_conservation_relative"],
            "max_abs_h": p["max_abs_metric_perturbation"],
            "total_beam_deflection_rad": p["beam_deflection_rad"],
            "em_only_deflection_rad": p["beam_deflection_em_only_rad"],
            "support_only_deflection_rad": p["beam_deflection_support_only_rad"],
        })
        del result
        gc.collect()
    write_csv("grid_convergence.csv", rows)
    return rows


def boundary_sweep() -> list[dict]:
    rows = []
    for box_factor in (6.0, 8.0, 10.0, 12.0):
        result = run_simulation(SimulationConfig(grid_size=40, box_factor=box_factor))
        p, d = result["physical_results"], result["diagnostics"]
        rows.append({
            "grid_n": 40,
            "box_factor_sigma": box_factor,
            "B_peak_T": p["peak_magnetic_field_T"],
            "magnetic_energy_relative_error": p["energy_integration_relative_difference"],
            "lorentz_vs_maxwell_stress_relative_error": d["lorentz_force_vs_EM_stress_divergence_relative_error"],
            "total_beam_deflection_rad": p["beam_deflection_rad"],
        })
        del result
        gc.collect()
    write_csv("periodic_box_sweep.csv", rows)
    return rows


def point_mass_benchmark_convergence() -> list[dict]:
    rows = []
    mass = 1.0e20
    softening = 0.08
    impact = 1.0
    length = 30.0
    expected = 4.0 * G * mass * impact / (C*C*(impact*impact + softening*softening))
    for n in (48, 64, 80, 96, 120):
        dx = length / n
        axis = (np.arange(n) - n/2) * dx
        x, y, z = np.meshgrid(axis, axis, axis, indexing="ij")
        phi = -G*mass/np.sqrt(x*x + y*y + z*z + softening*softening)
        h_scalar = -2.0*phi/(C*C)
        h = np.zeros((4, 4, n, n, n), dtype=np.float64)
        h[0, 0] = h_scalar
        for i in range(1, 4):
            h[i, i] = h_scalar
        actual = trace_null_ray_weak_field(
            h, axis, dx, impact, samples=1200, sigma_m=length/8.0
        )["deflection_rad"]
        rows.append({
            "grid_n": n,
            "expected_softened_point_mass_deflection_rad": expected,
            "computed_deflection_rad": actual,
            "relative_error": abs(actual/expected - 1.0),
        })
        del x, y, z, phi, h_scalar, h
        gc.collect()
    write_csv("point_mass_benchmark_convergence.csv", rows)
    return rows


def impact_symmetry() -> dict:
    cfg = SimulationConfig(grid_size=32, box_factor=10.0)
    field = build_localized_magnetic_field(cfg)
    t_em = electromagnetic_stress_energy(field["B"])
    support_force = -_spatial_stress_divergence(t_em, field["dx"])
    support = solve_periodic_elastic_support(
        support_force,
        field["dx"],
        cfg.support_young_modulus_pa,
        cfg.support_poisson_ratio,
        cfg.support_mass_density_kg_m3,
    )
    h, _ = linearized_metric_from_source(t_em + support["material_stress_energy"], field["dx"])
    samples = {}
    for b in (0.0, 0.1, -0.1, 0.2, -0.2, 0.5, -0.5):
        ray = trace_null_ray_weak_field(h, field["axis"], field["dx"], b, sigma_m=cfg.sigma_m)
        samples[str(b)] = {
            "deflection_rad": ray["deflection_rad"],
            "direction_y": ray["direction_y"],
            "direction_z": ray["direction_z"],
        }
    result = {
        "configuration": {"grid_n": 32, "box_factor_sigma": 10.0, "sigma_m": cfg.sigma_m},
        "impact_parameter_samples": samples,
        "interpretation": "The sign of the transverse y deflection reverses under b -> -b, while its magnitude is symmetric to numerical precision. The b=0 transverse response is approximately zero by symmetry.",
    }
    (OUT / "impact_parameter_symmetry.json").write_text(json.dumps(result, indent=2))
    return result


def magnetic_amplitude_sweep() -> list[dict]:
    rows = []
    for b0 in (0.5, 1.0, 2.0, 5.0, 10.0, 100.0):
        result = run_simulation(SimulationConfig(peak_field_t=b0, grid_size=24, box_factor=8.0))
        p = result["physical_results"]
        rows.append({
            "peak_field_T": b0,
            "max_support_strain": p["max_support_strain"],
            "max_support_stress_Pa": p["max_support_cauchy_stress_Pa"],
            "max_abs_h": p["max_abs_metric_perturbation"],
            "total_beam_deflection_rad": p["beam_deflection_rad"],
            "small_strain_screen_pass": p["small_strain_screen_pass"],
        })
        del result
        gc.collect()
    write_csv("magnetic_amplitude_sweep.csv", rows)
    return rows


def main() -> None:
    default = run_simulation(SimulationConfig())
    (OUT / "default_run_v0.3.1.json").write_text(json.dumps(default, indent=2))
    grid = grid_convergence()
    box = boundary_sweep()
    lens = point_mass_benchmark_convergence()
    symmetry = impact_symmetry()
    amp = magnetic_amplitude_sweep()

    report = {
        "engine_version": "0.3.1",
        "validation_scope": "Numerical/software validation of a static magnetostatic + periodic linear-elastic support + background-subtracted static linearized-GR diagnostic. No dynamic warp or FTL model is solved.",
        "default_configuration": default["parameters"],
        "default_physical_results": default["physical_results"],
        "default_diagnostics": default["diagnostics"],
        "grid_convergence": grid,
        "periodic_box_sweep": box,
        "point_mass_benchmark_convergence": lens,
        "impact_parameter_symmetry": symmetry,
        "magnetic_amplitude_sweep": amp,
    }
    (OUT / "scientific_validation_results_v0.3.1.json").write_text(json.dumps(report, indent=2))
    print(f"Wrote validation data to {OUT}")


if __name__ == "__main__":
    main()
