# Spacetime Lab v0.3.1 — Validation Summary

**Audit date:** 22 November 2026  
**Classification:** computational research prototype; static magnetostatic + periodic linear-elastic support + mean-subtracted static linearized-gravity diagnostic + first-order weak-field ray response.

## Software and numerical status

- Automated tests: **16 passed**.
- Relative `div(B)` diagnostic: `3.275e-15`.
- Magnetic-energy integral relative difference: `2.423e-7`.
- Lorentz-force / Maxwell-stress-divergence mismatch: `7.932e-4`.
- Elastic-equilibrium residual: `1.432e-15`.
- Combined flat-background spatial source-conservation residual: `1.719e-15`.
- Harmonic-gauge divergence residual: `5.628e-53`.

## Most important scientific finding

For the default configuration, the first-order ray-deflection decomposition is:

| Contribution | Deflection magnitude |
|---|---:|
| Electromagnetic source alone | `6.671e-39 rad` |
| Elastic-support source alone | `4.985e-30 rad` |
| Combined source | `4.985e-30 rad` |

The modeled elastic support's rest-density contrast dominates the computed response. The current output is therefore **not** a magnetic-field-only prediction. The components are algebraic source decompositions, not separately conserved systems.

## Critical caveat

Energy-condition flags are evaluated on the full EM + support source before periodic mean subtraction, whereas the periodic metric solver removes the spatial mean of every tensor component. Those flags do not certify the background-subtracted metric source as a standalone physical source.

## Numerical sensitivity

- Deflection changes by about `1.25%` from `40^3` to `64^3`, and about `16.3%` from `24^3` to `64^3` at fixed `8 sigma` box size.
- The point-mass ray benchmark improves from about `10.7%` relative error at `64^3` to `1.70%` at `120^3`; the production grid range does not reach that benchmark accuracy.
- At `6 sigma` box size, the Lorentz / Maxwell-stress mismatch is about `2.02%`; at `8 sigma`, about `0.0793%`.

## What this does not establish

No finite apparatus, full relativistic material model, nonlinear Einstein-Maxwell solution, time-dependent magnetic pulse, moving metric wall, warp bubble, superluminal propagation, causal controllability, or end-to-end FTL channel is modeled.

For full methods, references, and limitations, read [`SCIENTIFIC_VALIDATION_REPORT_v0.3.1.md`](SCIENTIFIC_VALIDATION_REPORT_v0.3.1.md).
