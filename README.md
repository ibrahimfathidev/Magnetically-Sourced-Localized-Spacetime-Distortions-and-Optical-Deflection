# Spacetime Lab — Three.js + Python Scientific Engine

**Version 0.3.1 · Research prototype · SI-unit calculations**

Spacetime Lab is a browser-based Three.js research visualization connected to a Python scientific backend. Version 0.3 adds a periodic linear-elastic support model for the currents that maintain a localized magnetostatic field. The backend computes the magnetic field, Maxwell stress-energy, elastic displacement/stress, flat-background source-balance diagnostics, a periodic linearized-gravity response, and a first-order weak-field optical-ray response.

It is a computational research prototype. It is **not** a complete nonlinear Einstein–Maxwell–elasticity solver, a warp-drive solution, or an FTL communication demonstration.

## Core scientific model (introduced in v0.3.0)

- A localized magnetic profile generated from a vector potential using periodic spectral derivatives.
- Maxwell stress-energy, integrated magnetic energy, current density and Lorentz-force diagnostics.
- A Fourier-space Navier–Cauchy solver for a homogeneous isotropic small-strain elastic medium in a periodic cell.
- Elastic displacement, strain, Cauchy stress and strain-energy density outputs.
- Material stress-energy combined with the electromagnetic source using the stated `(-,+,+,+)` convention.
- Flat-background spatial source-conservation, elastic-equilibrium and Lorentz-force/Maxwell-stress identity checks.
- Conditional WEC/NEC/DEC/SEC diagnostics for the combined source under the selected elastic-medium assumptions.
- A background-subtracted periodic linearized-gravity response and harmonic-gauge residual.
- A first-order weak-field ray deflection calculation, regression-tested against a point-mass lensing benchmark.
- Three.js display of computed magnetic-field samples and the calculated ray path. The ray curve is visually amplified; the numerical angle remains in radians and arcseconds.
- API controls for magnetic field, profile scale, impact parameter, grid size and support-medium material properties.

## Run locally (Windows)

Use Python 3.10 or newer.

Double-click `run_windows.bat`, or run:

```powershell
cd spacetime-threejs-sim
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn backend.main:app --reload --port 8000
```

Open `http://127.0.0.1:8000` in a modern desktop browser.

## Run locally (macOS / Linux)

```bash
cd spacetime-threejs-sim
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
./run_engine.sh
```

Open `http://127.0.0.1:8000`.

The browser loads Three.js r186 and fonts from CDNs, so the front end needs an internet connection. The Python computation runs locally. The API schema is available at `http://127.0.0.1:8000/docs`.

## Scientific model implemented

### 1. Localized magnetostatic source

The vector potential is

```text
A = (0, 0, A_z)
A_z = A0 exp[-(x² + y² + z²)/(2 sigma²)]
A0 = B0 sigma sqrt(e)
```

The magnetic field is constructed as `B = curl(A)`, so `div(B) = 0` analytically. The chosen profile is azimuthal about the z-axis and has a continuous-profile maximum magnitude `B0` at cylindrical radius `rho = sigma`, `z = 0`.

The source current and Lorentz force density are

```text
J = curl(B) / mu0
f_L = J x B
```

### 2. Electromagnetic stress-energy

The model assumes `E = 0` and a static magnetic field. In the local orthonormal frame:

```text
T_EM_00 = u_B = B²/(2 mu0)
T_EM_0i = 0
T_EM_ij = u_B delta_ij - B_i B_j/mu0
```

For a null vector `k = (1,n)` with `|n|=1`,

```text
T_EM_munu k^mu k^nu = [B² - (B.n)²] / mu0 >= 0
```

This is a statement about the classical Maxwell sector, not about the feasibility of a warp metric.

In the continuum magnetostatic equations and the stated stress-energy convention,

```text
div(T_EM spatial) = - f_L
```

The backend calculates both sides independently and reports their relative numerical mismatch.

### 3. Periodic linear-elastic current support

The current-carrying field has a nonzero Lorentz load. Version 0.3 models its static mechanical support as a homogeneous, isotropic, small-strain elastic continuum filling the periodic cell. It is a constitutive toy model, **not** a finite coil or apparatus design.

The solver uses

```text
sigma_Cauchy = lambda tr(epsilon) I + 2 mu epsilon
epsilon = sym(grad(u))
div(sigma_Cauchy) + f = 0
```

with

```text
mu     = E / [2(1 + nu)]
lambda = E nu / [(1 + nu)(1 - 2 nu)]
```

Defaults are `E = 200 GPa`, `nu = 0.30`, and `rho = 7800 kg/m³` as illustrative reference-medium parameters. The solver decomposes the load into longitudinal and transverse Fourier components and solves the periodic Navier–Cauchy equation. The zero mode is fixed to zero; any mean force is removed for the periodic solve and reported. A significant mean force would invalidate static periodic equilibrium.

For signature `(-,+,+,+)`, the material stress-energy contribution is

```text
rho_local ~= rho0 (1 - tr(epsilon))
T_mat_00 = rho_local c² + elastic_strain_energy
T_mat_0i = 0
T_mat_ij = -sigma_Cauchy_ij
```

The backend then forms `T_total = T_EM + T_mat` and checks the spatial flat-background divergence. WEC/NEC/DEC/SEC diagnostics are conditional on the selected support-medium model and its assumed density.

**Support-model limitations:** no real winding geometry, clamps, contacts, finite boundaries, Joule heating, thermal stress, magnetostriction or material heterogeneity are modeled. The homogeneous reference rest-energy mode is removed by the periodic metric solver; first-order local density variations from elastic volume strain are retained. Thus the metric still does not represent an isolated finite apparatus with realistic boundaries and full rest-mass distribution.

### 4. Background-subtracted linearized-gravity diagnostic

In harmonic gauge, the static trace-reversed perturbation obeys

```text
nabla²(bar h_munu) = -16 pi G T_total_munu / c⁴
h_munu = bar(h)_munu - 1/2 eta_munu bar(h)
```

A periodic Fourier Poisson operator is used and the zero mode is removed. The engine reports the harmonic-gauge residual. This is a background-subtracted periodic-cell linearized diagnostic, **not** a complete nonlinear or fully self-consistent Einstein–Maxwell–elasticity solution, nor an isolated asymptotically-flat solution.

The displayed curvature proxy is a coordinate-dependent norm of spatial second derivatives of `h_munu`, not a curvature invariant.

### 5. First-order optical response

The backend integrates the first-order transverse response of an initially x-directed light ray along its zeroth-order straight path. It reports the deflection angle in radians and arcseconds. The integration routine is regression-tested against a softened point-mass weak-lensing benchmark.

The result is a diagnostic for the current static weak-field metric approximation. It is not a prediction for a realizable magnet apparatus or a moving warp configuration.

## Inputs

- `peak_field_t`: nominal continuous-profile magnetic peak, `1e-4` to `100 T`.
- `sigma_m`: Gaussian profile scale, `0.02` to `5 m`.
- `impact_ratio`: `b/sigma`, `0.05` to `2.2`.
- `grid_size`: `24³` through `64³`.
- `support_young_modulus_pa`: elastic Young's modulus `E`, `1e6` to `1e13 Pa`.
- `support_poisson_ratio`: `-0.49` to `0.49`.
- `support_mass_density_kg_m3`: `100` to `30000 kg/m³`.

The periodic box size is `8 sigma` by default.

## Tests

Run:

```bash
pytest -q
```

The test suite checks numerical `div(B)`, magnetic-energy scaling, Maxwell NEC, elastic equilibrium, flat-background source balance, the `J x B` / Maxwell-stress identity, small-strain behavior, point-mass weak-lensing recovery, API behavior and input validation.

## Folder structure

```text
spacetime-threejs-sim/
├── backend/
│   ├── main.py
│   ├── physics_engine.py
│   └── elastic_support.py
├── docs/
│   ├── MODEL_EQUATIONS.md
│   └── SCIENTIFIC_SCOPE.md
├── results/
│   ├── default_run.json
│   └── DEFAULT_RUN_SUMMARY.md
├── src/
│   ├── main.js
│   └── science-client.js
├── tests/
├── validation/
│   ├── run_validation.py
│   ├── SCIENTIFIC_VALIDATION_REPORT_v0.3.1.md
│   └── results/ (JSON + CSV sweeps)
├── index.html
├── styles.css
├── requirements.txt
├── run_windows.bat
└── run_engine.sh
```

## What is not implemented

- A finite, physically specified coil/support apparatus and realistic mechanical boundary conditions.
- A complete coupled electrodynamic/magneto-elastic material model.
- A nonlinear or time-dependent Einstein–Maxwell–elasticity evolution.
- An isolated-source asymptotically-flat metric solution for the complete apparatus.
- A moving metric wall, soliton or warp bubble.
- A superluminal solution, horizon analysis or causal controllability.
- A physically complete optical receiver and noise/error model.
- An end-to-end faster-than-light communication channel.

See `SCIENTIFIC_STATUS.md` and `docs/SCIENTIFIC_SCOPE.md` before using screenshots or results in an application or research submission.

## Scientific validation (v0.3.1)

Run the numerical validation sweeps from the project root:

```bash
python validation/run_validation.py
```

The script writes reproducible JSON and CSV outputs under `validation/results/`. Read `validation/SCIENTIFIC_VALIDATION_REPORT_v0.3.1.md` before using any result in a portfolio or research submission.

Important interpretation notes added in v0.3.1:

- The periodic metric solver removes the spatial mean of every stress-energy component. The local energy-condition flags are computed on the full source before that removal; they do not certify the background-subtracted metric source as a standalone physical source.
- The default ray deflection is dominated by the elastic support medium's rest-density contrast. The EM-only and support-only deflection values are linear source-component diagnostics, not separate conserved systems.
- The `1e-3` small-strain screen is a conservative reporting heuristic only. It is not a universal yield or failure criterion.
- The point-mass ray benchmark is resolution-sensitive; inspect `point_mass_benchmark_convergence.csv`.

The numerical results validate selected calculations within this model's scope. They do not validate a physical apparatus, moving spacetime profile, warp drive, superluminal propagation, or FTL communication.
