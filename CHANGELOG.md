# Changelog

## v0.3.1 — Scientific validation diagnostics

- Added an explicit record of the periodic mean stress-energy removed before the metric solve.
- Added EM-only, support-only and support rest-density-contrast optical response diagnostics; component contributions are clearly marked as algebraic decompositions, not independently conserved sources.
- Added an explicit note explaining that full-source energy-condition flags are evaluated before the metric solver's zero-mode subtraction.
- Added a conservative `1e-3` small-strain reporting screen (heuristic, not a material failure criterion).
- Added validation sweeps for grid convergence, periodic-box sensitivity, point-mass ray-benchmark convergence, impact-parameter symmetry and magnetic-field amplitude.
- Added a scientific validation report and reproducible validation script.
- No warp bubble, dynamic metric, superluminal propagation or FTL communication solver was added.

## v0.3.0 — Periodic linear-elastic current-support model

- Added a Fourier-space Navier-Cauchy solver for homogeneous isotropic small-strain elasticity in a periodic cell.
- Added elastic displacement, strain, Cauchy stress and strain-energy density outputs.
- Added material stress-energy using the stated `(-,+,+,+)` convention.
- Added a combined EM + elastic-support source and flat-background spatial stress-divergence check.
- Added independent comparison of `J x B` with the negative divergence of the Maxwell stress.
- Added conditional combined-source WEC/NEC/DEC/SEC diagnostics.
- Updated the linearized metric calculation to receive the combined source and report its gauge residual.
- Added API controls for Young's modulus, Poisson ratio and support-medium density.
- Updated Three.js scientific panel and result JSON to display support and conservation diagnostics.
- Retained limitations: idealized periodic material, homogeneous reference rest-energy zero-mode removal, no finite apparatus, no time-dependent warp, no FTL model.

## v0.2.0 — Python scientific engine

- Added a FastAPI backend and SI-unit magnetic field model.
- Generated a localized magnetic field from an analytic vector potential.
- Added Maxwell stress-energy, magnetic energy integration and energy-condition diagnostics for the EM sector.
- Added a periodic spectral componentwise linearized-gravity response and harmonic-gauge residual.
- Added a first-order weak-field null-ray deflection calculation.
- Added point-mass weak-lensing regression coverage.
- Connected computed field samples and display-amplified ray path to the Three.js scene.
- Added result JSON export, CLI runner, Windows launcher, documentation and tests.

## v0.1.0 — Three.js concept visualization

- Added a 3D conceptual transmitter / metric-profile / optical receiver scene.
- Added a clearly labelled illustrative toy response for the binary readout.

## v0.3.1 — Scientific validation diagnostics

- Added an explicit record of the periodic mean stress-energy removed before the metric solve.
- Added EM-only, support-only and support rest-density-contrast optical response diagnostics; component contributions are clearly marked as algebraic decompositions, not independently conserved sources.
- Added an explicit note explaining that full-source energy-condition flags are evaluated before the metric solver's zero-mode subtraction.
- Added a conservative `1e-3` small-strain reporting screen (heuristic, not a material failure criterion).
- Added validation sweeps for grid convergence, periodic-box sensitivity, point-mass ray-benchmark convergence, impact-parameter symmetry and magnetic-field amplitude.
- Added a scientific validation report and reproducible validation script.
- No warp bubble, dynamic metric, superluminal propagation or FTL communication solver was added.
