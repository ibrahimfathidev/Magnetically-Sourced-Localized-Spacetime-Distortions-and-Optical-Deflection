# Scientific scope and use in a portfolio — v0.3.1

## Accurate project description

“An interactive Three.js research visualization connected to a Python backend that calculates a localized magnetostatic Maxwell field, models its current-support stresses using a homogeneous isotropic periodic linear-elastic continuum, checks flat-background source-stress balance, computes a background-subtracted periodic linearized-gravity diagnostic, and estimates first-order weak-field light-ray deflection.”

## Claims supported by the current implementation

- The magnetic field is generated as the curl of an analytic vector potential.
- Numerical periodic Fourier derivatives are used to evaluate `div(B)`, current density and Lorentz force.
- The classical electromagnetic stress-energy tensor is computed in SI units.
- A homogeneous isotropic linear-elastic periodic medium is solved for the static support stresses and displacement that balance the magnetic load.
- The engine reports the elastic equilibrium residual and the difference between `J x B` and the negative divergence of the discretized Maxwell stress.
- The combined source's spatial stress divergence is checked in the flat-background static approximation.
- WEC, NEC, DEC and SEC diagnostics are computed conditionally in the local rest frame of the selected elastic-medium model.
- A static periodic-box linearized metric response is computed from the combined source with the homogeneous Fourier mode removed.
- A first-order weak-field optical ray response is calculated and tested against a point-mass lensing benchmark.

## Important assumptions and limitations

- The support medium fills a periodic cell and is homogeneous, isotropic and linearly elastic at small strain.
- No physical winding, finite coil, clamping, attachment, contact, thermal stress, Joule heating or material heterogeneity is modeled.
- The uniform support rest-energy background is used in the local energy-condition check but its Fourier zero mode is removed from the periodic Minkowski metric solve.
- Source conservation is checked in the flat-background static approximation, not as a full nonlinear covariant conservation law in a solved curved spacetime.
- The metric solver is linearized, static and periodic; it is not an isolated asymptotically-flat Einstein-Maxwell-elasticity solution.
- The optical ray uses a first-order weak-field/Born approximation.

## Claims not supported

Do not state that the project has:

- generated a physical warp bubble;
- demonstrated a positive-energy superluminal source;
- solved the full nonlinear Einstein-Maxwell-elasticity equations;
- demonstrated FTL propagation or communication;
- predicted an experimentally measurable deflection from a realizable magnetic apparatus;
- experimentally tested a device.

## Recommended portfolio wording

Use “theoretical/computational investigation,” “periodic linear-elastic support model,” “flat-background source-balance diagnostic,” “background-subtracted linearized metric,” and “first-order optical-ray calculation.” Avoid “discovered,” “proved FTL,” “built a warp drive,” or “verified a working superluminal system.”

## Next research gates

1. Replace the idealized periodic medium with a finite, explicitly modeled current-carrying apparatus and realistic boundary conditions.
2. Develop a consistent magneto-elastic/electrodynamic model including electric fields, current carriers, material constitutive response, heating and external supports where relevant.
3. Replace the periodic zero-mode-subtracted metric diagnostic with appropriate isolated-source or otherwise physically justified boundary conditions.
4. Validate the linearized metric and geodesic calculations against additional analytic benchmarks and grid-convergence studies.
5. Only then formulate a time-dependent coupled evolution problem. Moving metric profiles, superluminal propagation, horizons and causal controllability remain separate unresolved questions.

## v0.3.1 audit clarifications

- The local WEC/NEC/DEC/SEC flags apply to the full local-frame source before the periodic metric solver removes the spatial mean of each tensor component. They do not certify the mean-subtracted metric source as a standalone material source.
- The default optical response is dominated by the first-order rest-density contrast of the idealized elastic support continuum. The EM-only and support-only ray angles are algebraic components of a linearized calculation; each source component is not separately conserved.
- Ray deflection is resolution-sensitive. Use the included point-mass convergence table and do not imply a high-precision optical prediction from the default `40^3` grid.
- The periodic homogeneous support medium and removed rest-energy background do not model a finite apparatus in vacuum. A finite source and physically justified boundary/background are required before interpreting the metric as that of a real apparatus.
