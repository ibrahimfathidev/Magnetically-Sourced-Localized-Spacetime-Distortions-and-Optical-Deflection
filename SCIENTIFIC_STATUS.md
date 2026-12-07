# Scientific status — Spacetime Lab v0.3.1

## Classification

**Computational research prototype.** The backend models a localized static magnetostatic Maxwell field and an ideal periodic homogeneous isotropic linear-elastic continuum that statically balances its magnetic Lorentz load. It checks flat-background source-stress balance, computes a mean-subtracted periodic static linearized-gravity diagnostic, and estimates a first-order weak-field optical ray response.

## v0.3.1 validation status

- `pytest -q`: **16 tests passed**.
- Magnetic-field `div(B)` diagnostic: `3.275e-15` relative for the default run.
- Magnetic-energy integration relative difference: `2.423e-7` for the default run.
- `J x B` / Maxwell-stress-divergence relative mismatch: `7.932e-4` for the default run.
- Periodic elastic equilibrium relative residual: `1.432e-15`.
- Combined flat-background spatial source-conservation relative residual: `1.719e-15`.
- Harmonic-gauge divergence residual: `5.628e-53` for the default static periodic solve.
- Grid, box-size, point-mass ray-benchmark, impact-symmetry and magnetic-amplitude sweeps are included in `validation/results/`.

These are numerical checks of the implemented equations and numerical routines. They are not an independent validation of a physical warp source or an FTL mechanism.

## Important findings from the audit

### Optical response decomposition

For the default configuration, the first-order ray-deflection components are:

- EM stress-energy component: `6.671e-39 rad`.
- Elastic-support component: `4.985e-30 rad`.
- Combined source: `4.985e-30 rad`.

The support rest-density-contrast component alone accounts for almost all of the support contribution. The support rest-energy-density contrast peaks at `1.888e15 J/m^3`, approximately `4.744e9` times the peak EM magnetic energy density in the same model.

These are algebraic source-decomposition diagnostics. The EM and support parts are not independently conserved; only the combined source is balanced in the static flat-background periodic approximation. The current model therefore does not provide a clean magnetic-field-only prediction of optical deflection.

### Energy-condition interpretation

The combined local-frame WEC/NEC/DEC/SEC flags are evaluated on the full EM + elastic-support source **before** periodic mean subtraction. The metric solver removes the spatial mean of every tensor component, including the very large homogeneous support rest-energy density. Therefore the displayed full-source energy-condition flags do not certify the background-subtracted metric source as a standalone physical source, and they do not define a global GR background solution.

### Resolution and boundary sensitivity

At fixed `8 sigma` box size, the deflection changes by approximately `1.25%` between `40^3` and `64^3`, but by about `16.3%` between `24^3` and `64^3`. The softened point-mass ray benchmark is resolution-sensitive: its relative error decreases from about `10.7%` at `64^3` to `1.70%` at `120^3` under the benchmark settings. The default ray value must therefore be reported as a low-resolution first-order diagnostic, not as a high-precision prediction.

The `6 sigma` periodic box gives a `2.02%` mismatch in the Lorentz-force/Maxwell-stress identity at `40^3`, while `8 sigma` gives `0.0793%`. A `10 sigma` box reduces this mismatch further, but grid resolution should be increased along with box size.

### Small-strain screen

The project reports a conservative `1e-3` maximum-strain screen for the linear-elastic toy model. It is not a universal material failure criterion. At `100 T`, the model reaches about `2.25e-2` maximum strain and is flagged outside this reporting screen.

## Model limitations

1. Static magnetostatic source only (`E=0`); no dynamic Maxwell pulse or induced electric-field evolution.
2. Current distribution is prescribed from `J=curl(B)/mu0`; carrier dynamics, conductivity/superconducting response and Joule heating are omitted.
3. Support medium is a homogeneous periodic elastic continuum, not a finite coil, winding, frame, clamps, contacts or vacuum-bounded apparatus.
4. Elastic stress-energy is a first-order nonrelativistic/small-strain approximation, not a full covariant relativistic-elasticity constitutive model.
5. Metric solve is static, linearized, periodic and mean-subtracted; it is not a nonlinear Einstein–Maxwell–elasticity solution with isolated-source boundary conditions.
6. Curvature output is a coordinate-dependent second-derivative proxy, not a curvature invariant.
7. Ray tracing is a first-order straight-path/Born approximation, not full nonlinear null-geodesic evolution in a time-dependent metric.
8. No moving metric wall, warp bubble, superluminal propagation, horizon/causal-control analysis, or end-to-end FTL information transfer is modeled.

## Research references and comparison

- Helmerich et al. (2024), *Analyzing warp drive spacetimes with Warp Factory*, provides a useful numerical-analysis comparator for metric and energy-condition evaluation.
- Santiago, Schuster & Visser (2022), *Generic warp drives violate the null energy condition*, is a critical reference for interpreting positive Eulerian energy claims.
- Melvin (1965) and Bini & Mashhoon (2022) provide exact/static Einstein–Maxwell magnetic-spacetime context; they do not describe the moving pulse in this project.
- Williams (1989) provides a relativistic elastic energy-momentum framework, illustrating why the current small-strain continuum stress-energy is an approximation.

## Next scientific gates

1. Replace the periodic homogeneous medium with a finite, explicit current-carrying apparatus and vacuum exterior.
2. Use a relativistic or carefully controlled nonrelativistic elastic constitutive model with current carriers and mechanical boundary conditions.
3. Solve a source-conserved Einstein–Maxwell–matter model with a physically justified background/boundary, not just a mean-subtracted homogeneous medium in a Minkowski periodic cell.
4. Improve ray integration and benchmark the production-resolution regime.
5. Only then formulate a time-dependent coupled evolution problem. Moving profiles, superluminal propagation, horizons and causal controllability remain separate unresolved questions.
