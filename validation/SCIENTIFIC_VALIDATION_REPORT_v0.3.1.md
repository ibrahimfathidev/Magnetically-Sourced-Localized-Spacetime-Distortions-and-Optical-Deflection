# Scientific Validation Report — Spacetime Lab v0.3.1

**Audit date:** 22 November 2026  
**Project classification:** Theoretical/computational research prototype  
**Scope audited:** Static magnetostatic Maxwell source + homogeneous periodic linear-elastic support + background-subtracted static linearized-gravity diagnostic + first-order weak-field optical ray response.

> **Executive finding:** The current code passes its software tests and several internal numerical consistency checks for the specified idealized periodic model. It does **not** validate a physical warp configuration, a moving metric pulse, superluminal propagation, or faster-than-light communication. The most important interpretive issue found in this audit is that the computed laser deflection is dominated by the modeled support medium's rest-mass-density redistribution, not by the electromagnetic stress-energy alone.

## 1. What was validated

The audit checked:

1. Vector-potential construction of a localized magnetic field and its numerical divergence.
2. Magnetic energy against the analytic infinite-domain integral for the selected Gaussian profile.
3. The magnetostatic identity between Lorentz force density and the divergence of Maxwell stress.
4. Periodic linear-elastic equilibrium of the idealized support continuum.
5. Flat-background spatial stress conservation of the combined EM + support source.
6. The weak-field point-mass ray-deflection regression benchmark and its grid sensitivity.
7. Sign-reversal symmetry under positive/negative impact parameter.
8. Sensitivity to grid resolution, periodic-box size, and magnetic-field amplitude.
9. Scope consistency between the energy-condition report and the mean-subtracted source used by the periodic metric solver.

The audit was performed against the source code and rerunnable numerical scripts included in this repository. It is a software and model-consistency audit, not an independent proof of the underlying physical hypothesis.

## 2. Test-suite result

```text
pytest -q
16 passed
```

The tests include Maxwell-field checks, analytic energy scaling, Maxwell-sector NEC checks in multiple null directions, elastic equilibrium, combined flat-background source balance, a softened point-mass weak-lensing benchmark, source-decomposition linearity, impact-parameter sign symmetry, API behavior, input validation, and the small-strain reporting screen.

Passing unit tests means the implemented equations and numerical routines satisfy the encoded tests. It does not prove the selected material model or the proposed warp/FTL mechanism is physically realizable.

## 3. Default run — numerical findings

Default parameters:

- Nominal continuous-profile field peak: `B0 = 1 T`
- Gaussian profile scale: `sigma = 0.25 m`
- Impact parameter: `b/sigma = 0.8`
- Grid: `40^3`
- Periodic box: `8 sigma`
- Elastic reference medium: `E = 200 GPa`, `nu = 0.30`, `rho0 = 7800 kg/m^3`

| Diagnostic | Result | Interpretation |
|---|---:|---|
| Grid-sampled peak magnetic field | `1.000034 T` | Close to the specified continuous-profile peak |
| Magnetic energy integral relative difference | `2.4233e-7` | Excellent agreement with the analytic infinite-domain integral for this box/grid |
| Relative `div(B)` diagnostic | `3.2750e-15` | Spectral construction is divergence-free to numerical precision |
| `J x B` vs. negative Maxwell-stress-divergence mismatch | `7.9315e-4` | About `0.0793%` for the default grid and box |
| Elastic equilibrium relative residual | `1.4318e-15` | Periodic linear-elastic solver balances the centered load to numerical precision |
| Combined spatial source-conservation residual | `1.7190e-15` | Static flat-background periodic stress-balance diagnostic |
| Harmonic-gauge divergence residual | `5.6281e-53` | Very small for the static, periodic, mean-subtracted linearized calculation |
| Maximum metric perturbation | `2.5513e-30` | Safely within the weak-field magnitude regime for this diagnostic |
| Maximum support strain | `2.2505e-6` | Below the project's conservative `1e-3` reporting screen |
| Total first-order ray deflection | `4.9854e-30 rad` | Mathematical output of this static partial model; not an apparatus prediction |

## 4. Critical finding: the support medium dominates the reported optical response

The source was decomposed linearly into its EM and elastic-support contributions. For the default run:

| Contribution | First-order deflection magnitude |
|---|---:|
| EM stress-energy component alone | `6.6707e-39 rad` |
| Elastic-support component alone | `4.9854e-30 rad` |
| Combined source | `4.9854e-30 rad` |
| Support rest-density-contrast component alone | `4.9854e-30 rad` |

The support-only component is approximately `7.47e8` times the EM-only component. The peak support rest-energy-density contrast is `1.8876e15 J/m^3`, approximately `4.74e9` times the peak EM magnetic energy density (`3.9791e5 J/m^3`).

**Meaning:** In this version, the computed ray deflection is overwhelmingly driven by the first-order redistribution of the assumed dense elastic continuum (`rho_local ~= rho0 (1 - tr(epsilon))`). It is not a clean calculation of magnetic-field-only gravitational deflection. The decomposition terms are mathematical source components; they are not independently conserved physical systems. Only the combined source is used for the combined conservation diagnostic.

This does not establish that a realistic coil or support assembly would produce the same redistribution or deflection. The current support is a homogeneous periodic continuum, not a finite apparatus.

## 5. Critical finding: energy-condition labels and the metric source use different zero-mode conventions

The code evaluates the local-frame WEC/NEC/DEC/SEC flags on the **full** EM + support stress-energy before spatial-mean subtraction. The default combined source passes those local checks. However, the periodic Poisson metric solver removes the spatial mean of each tensor component, including the very large homogeneous support rest-energy density (`mean T00 ~= 7.0103e20 J/m^3`).

Consequently:

- The reported full-source energy-condition flags describe the un-subtracted local source under the assumed elastic-medium model.
- The periodic metric diagnostic is sourced by the spatially mean-subtracted contrast tensor.
- Those full-source flags do **not** certify the contrast tensor as a standalone physical source, nor do they provide a complete GR solution for the homogeneous background.
- A homogeneous massive medium filling a periodic box is not an isolated apparatus in an asymptotically flat Minkowski background. A physically justified background solution or a finite apparatus surrounded by vacuum is needed before interpreting the gravitational field as that of a real source.

The UI and JSON now state this distinction explicitly. The `1e-3` small-strain screen is also identified as a conservative reporting heuristic, not a universal material failure criterion.

## 6. Grid-convergence results

For fixed box factor `8 sigma`, the grid sweep produced:

| Grid | Peak B (T) | Magnetic energy relative error | `J x B` / Maxwell-stress mismatch | Total deflection (rad) |
|---:|---:|---:|---:|---:|
| 24^3 | 1.000053 | 4.69e-8 | 7.29e-4 | 4.341e-30 |
| 32^3 | 0.999958 | 1.41e-7 | 7.75e-4 | 4.768e-30 |
| 40^3 | 1.000034 | 2.42e-7 | 7.93e-4 | 4.985e-30 |
| 48^3 | 0.999971 | 3.04e-7 | 8.20e-4 | 4.974e-30 |
| 56^3 | 1.000025 | 3.46e-7 | 8.22e-4 | 5.006e-30 |
| 64^3 | 0.999978 | 3.76e-7 | 8.32e-4 | 5.048e-30 |

The magnetic peak, integrated magnetic energy, and stress identity are stable for these settings. The ray deflection changes by about `1.25%` between `40^3` and `64^3`, but by about `16.3%` between `24^3` and `64^3`. Therefore the default optical number should be reported with grid sensitivity and not as a high-precision prediction.

## 7. Periodic-box sensitivity

At fixed `40^3` grid:

| Box size | Magnetic energy relative error | `J x B` / Maxwell-stress mismatch | Peak B (T) |
|---:|---:|---:|---:|
| `6 sigma` | `3.6201e-4` | `2.0221e-2` | `0.999238` |
| `8 sigma` | `2.4233e-7` | `7.9315e-4` | `1.000034` |
| `10 sigma` | `6.2578e-12` | `9.1501e-6` | `1.000000` |
| `12 sigma` | `1.8557e-15` | `3.5152e-8` | `0.997323` |

A `6 sigma` box is too small for the current default identity tolerance; the mismatch slightly exceeds `2%`. A `10 sigma` box sharply reduces periodic-tail mismatch. At `12 sigma`, the fixed grid is too coarse to resolve the peak as accurately, so the box size and grid resolution must be increased together. The default `8 sigma` setting is numerically acceptable for the current prototype, but `10 sigma` with a correspondingly finer grid is a useful follow-up study.

## 8. Optical ray benchmark and symmetry

The weak-field ray integrator is compared with a softened point-mass lensing reference. For the selected benchmark, relative error decreases with resolution:

| Grid | Relative error |
|---:|---:|
| 48^3 | `96.5%` |
| 64^3 | `10.7%` |
| 80^3 | `9.56%` |
| 96^3 | `4.49%` |
| 120^3 | `1.70%` |

This shows that the ray method needs adequate spatial resolution; the existing `120^3` unit-test benchmark is much better resolved than the `40^3` default run. The `64^3` model limit cannot reach the `5%` benchmark target under this specific test. The test is a numerical regression of the ray integrator, not validation of the magnetic/support source.

For an axisymmetric setup, the numerical ray response has the expected parity: changing the sign of the impact parameter reverses the signed transverse deflection while keeping its magnitude symmetric; the on-axis transverse deflection is approximately zero. This is a useful geometry check, not a detector-performance claim.

## 9. Amplitude sweep and model-domain warning

The support strain scales approximately as `B0^2` in this linear-elastic toy model. At `100 T`, the maximum strain reaches approximately `2.25e-2`, which exceeds the project's conservative `1e-3` small-strain reporting screen. That case is flagged as outside the preferred small-strain reporting regime. The code does not include a material yield/failure model, so a passing strain screen alone is not evidence of a real material assembly's strength.

## 10. Scientific model limitations that remain

1. The field is static (`E = 0`) and magnetostatic; no time-dependent pulse or induced electric field evolution is solved.
2. The current distribution is prescribed from `J = curl(B)/mu0`; current-carrier dynamics, conductivity, superconducting constitutive behavior, and Joule heating are not modeled.
3. The support medium is a homogeneous, isotropic, linear-elastic periodic continuum—not a finite coil, winding, frame, clamps, contacts, or vacuum-bounded apparatus.
4. The elastic stress-energy is a first-order nonrelativistic/small-strain approximation, not a full covariant relativistic-elasticity constitutive model.
5. The metric is static, linearized, periodic, and background-subtracted. It is not a nonlinear Einstein–Maxwell–elasticity solution with isolated-source boundary conditions.
6. The curvature visualization is a coordinate-dependent second-derivative proxy, not a curvature invariant.
7. The ray calculation is a first-order straight-path/Born approximation with numerical metric gradients; it is not a full nonlinear null-geodesic integration in a time-dependent metric.
8. No moving metric wall, warp bubble, superluminal propagation, causal horizon analysis, causal controllability, or end-to-end FTL information channel is modeled.

## 11. Validation verdict

**Software/numerical status:** The encoded unit tests pass (`16/16`). Several internal identities, source-balance residuals, analytic magnetic-energy comparison, impact-parameter symmetry, and the point-mass ray benchmark behave as expected within their tested regimes.

**Physical-model status:** Partial and highly idealized. The support model and periodic mean subtraction materially affect the gravitational diagnostic. The optical response is dominated by support rest-density redistribution, not by the EM tensor alone.

**Warp/FTL status:** Not tested or demonstrated. The current model contains no moving metric profile or superluminal propagation equation.

## 12. Next validation gates

1. Replace the periodic homogeneous medium with a finite, explicitly defined current-carrying apparatus and vacuum exterior.
2. Use a relativistic or carefully controlled nonrelativistic elastic constitutive model with current carriers and mechanical boundary conditions; include external supports.
3. Solve a source-conserved Einstein–Maxwell–matter model with physically justified boundaries/background rather than subtracting a homogeneous massive medium from a Minkowski periodic cell.
4. Improve the null-geodesic solver and benchmark it at resolutions comparable to the production simulation grid.
5. Only after these steps, study time-dependent field evolution and ask whether any self-consistent metric configuration propagates superluminally while respecting the required causal and energy constraints.

## References

1. C. Helmerich, J. Fuchs, A. Bobrick, L. Sellers, B. Melcher, and G. Martire, “Analyzing warp drive spacetimes with Warp Factory,” *Classical and Quantum Gravity* **41** (2024), 095009. DOI: [10.1088/1361-6382/ad2e42](https://doi.org/10.1088/1361-6382/ad2e42); [arXiv:2404.03095](https://arxiv.org/abs/2404.03095).
2. J. Santiago, S. Schuster, and M. Visser, “Generic warp drives violate the null energy condition,” *Physical Review D* **105** (2022), 064038. DOI: [10.1103/PhysRevD.105.064038](https://doi.org/10.1103/PhysRevD.105.064038).
3. M. A. Melvin, “Dynamics of Cylindrical Electromagnetic Universes,” *Physical Review* **139** (1965), B225. DOI: [10.1103/PhysRev.139.B225](https://doi.org/10.1103/PhysRev.139.B225).
4. D. Bini and B. Mashhoon, “Static and dynamic Melvin universes,” *Physical Review D* **105** (2022), 124012. DOI: [10.1103/PhysRevD.105.124012](https://doi.org/10.1103/PhysRevD.105.124012); [arXiv:2202.02033](https://arxiv.org/abs/2202.02033).
5. D. N. Williams, “The elastic energy-momentum tensor in special relativity,” *Annals of Physics* **196** (1989), 345–360. DOI: [10.1016/0003-4916(89)90181-4](https://doi.org/10.1016/0003-4916(89)90181-4).
6. J. Yoo, “General Relativity” course notes (2025), section on linearized Einstein equations and harmonic gauge; see also the stated harmonic-gauge requirement `partial^mu T_munu = 0` in the linearized theory. Course note: [University of Zurich PDF](https://www.astro.uzh.ch/~jyoo/class/2025/ch.6.pdf).
7. Weak-field point-mass lensing reference `alpha = 4GM/(b c^2)`: University of Zurich course notes, [Weak Gravitational Lensing](https://www.astro.uzh.ch/~jyoo/class/2019/lectures/ch5.pdf).
