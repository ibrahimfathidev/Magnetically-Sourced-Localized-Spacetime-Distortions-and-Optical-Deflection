# Scientific validation package

This folder contains reproducible numerical checks for Spacetime Lab v0.3.1.

## Run

From the project root, in an environment with `requirements.txt` and `requirements-dev.txt` installed:

```bash
python validation/run_validation.py
pytest -q
```

## Outputs

- `SCIENTIFIC_VALIDATION_REPORT_v0.3.1.md` — interpretation, numerical findings, caveats and references.
- `results/default_run_v0.3.1.json` — complete default configuration and diagnostics.
- `results/scientific_validation_results_v0.3.1.json` — combined validation metadata and sweeps.
- `results/grid_convergence.csv` — resolution sweep.
- `results/periodic_box_sweep.csv` — periodic-domain sensitivity.
- `results/point_mass_benchmark_convergence.csv` — ray-integrator benchmark convergence.
- `results/impact_parameter_symmetry.json` — signed impact-parameter parity check.
- `results/magnetic_amplitude_sweep.csv` — support-strain sensitivity to magnetic amplitude.

## Interpretation boundary

These are tests of the implemented numerical model and selected equations. They are not a peer review, a validation of a physical apparatus, a solution of the full nonlinear Einstein-Maxwell-elasticity system, or evidence for a moving warp profile, superluminal propagation, or faster-than-light communication. Read the full report before citing numerical values.
