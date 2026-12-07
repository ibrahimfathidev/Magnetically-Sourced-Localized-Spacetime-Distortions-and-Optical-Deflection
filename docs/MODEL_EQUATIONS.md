# Model equations — Spacetime Lab scientific engine v0.3.1

This document specifies the calculations implemented in the backend. Inputs and outputs use SI units unless stated otherwise.

## 1. Constants, signature and coordinates

- `c = 299792458 m s^-1`
- `G = 6.67430e-11 m^3 kg^-1 s^-2`
- `mu0 = 1.25663706212e-6 N A^-2`
- `epsilon0 = 1/(mu0 c^2)`
- Metric signature: `(-,+,+,+)`
- Time coordinate: `x^0 = ct`
- Spatial coordinates: Cartesian `(x,y,z)`

Energy density and stress-energy components are in `J m^-3`; spatial stress has the same units as pressure.

## 2. Localized magnetostatic field

The vector potential is

\[
A_\mu=(0,0,0,A_z),\qquad
A_z=A_0\exp\left[-\frac{x^2+y^2+z^2}{2\sigma^2}\right],
\]

with `A0 = B0 sigma sqrt(e)`. The field is built as `B = curl(A)`, so `div(B)=0` analytically. In the continuum,

\[
B_x=-B_0\sqrt e\,\frac{y}{\sigma}e^{-r^2/(2\sigma^2)},\quad
B_y=B_0\sqrt e\,\frac{x}{\sigma}e^{-r^2/(2\sigma^2)},\quad B_z=0.
\]

The field is azimuthal about the z-axis. Its continuous maximum magnitude is `B0` at cylindrical radius `rho=sigma`, `z=0`. The numerical grid uses periodic Fourier derivatives in a cubic cell; the Gaussian is very small, but not identically zero, at the cell boundary.

The magnetostatic current and Lorentz force are

\[
\mathbf J=\frac{1}{\mu_0}\nabla\times\mathbf B,\qquad
\mathbf f_L=\mathbf J\times\mathbf B.
\]

## 3. Electromagnetic stress-energy

For `E=0`, the local orthonormal-frame components are

\[
u_B=\frac{B^2}{2\mu_0},\qquad T^{EM}_{00}=u_B,\qquad T^{EM}_{0i}=0,
\]

\[
T^{EM}_{ij}=u_B\delta_{ij}-\frac{B_iB_j}{\mu_0}.
\]

For a null vector `k^mu=(1,n^i)`, `|n|=1`,

\[
T^{EM}_{\mu\nu}k^\mu k^\nu
=\frac{B^2-(\mathbf B\cdot\mathbf n)^2}{\mu_0}\geq0.
\]

This is the energy-condition result for the classical electromagnetic sector only.

The continuum Maxwell identity in these conventions is

\[
\partial_j T^{EM}_{ij}=-f_{L,i}.
\]

The code computes both `J x B` and the negative divergence of the discrete Maxwell stress. Their small difference is reported as a spectral-discretization/product-aliasing diagnostic.

The infinite-domain energy integral for the chosen profile is

\[
E_B^{(\infty)}=\frac{e\pi^{3/2}}{2\mu_0}B_0^2\sigma^3.
\]

The finite-grid numerical integral is compared with this reference.

## 4. Periodic linear-elastic current support

### 4.1 Constitutive model

The current distribution experiences `f_L = J x B`. In the current model, the field is embedded in a **homogeneous, isotropic, small-strain elastic continuum** filling the periodic computational cell. This is a mathematical support model, not a coil winding or finite apparatus design.

The Cauchy stress is tension-positive:

\[
\sigma_{ij}=\lambda\,\epsilon_{kk}\delta_{ij}+2\mu\epsilon_{ij},
\qquad
\epsilon_{ij}=\frac12(\partial_i u_j+\partial_j u_i).
\]

The static equilibrium equation is

\[
\partial_j\sigma_{ij}+f_i=0.
\]

The material parameters are Young's modulus `E`, Poisson ratio `nu`, and rest-mass density `rho`, with

\[
\mu=\frac{E}{2(1+\nu)},\qquad
\lambda=\frac{E\nu}{(1+\nu)(1-2\nu)}.
\]

### 4.2 Fourier solution

For each nonzero periodic wave vector `k`, the Navier-Cauchy equation becomes

\[
[\mu k^2 I+(\lambda+\mu)\mathbf k\mathbf k^T]\,\tilde{\mathbf u}
=\tilde{\mathbf f}.
\]

Using longitudinal and transverse projections,

\[
\tilde{\mathbf u}_T=\frac{\tilde{\mathbf f}_T}{\mu k^2},\qquad
\tilde{\mathbf u}_L=\frac{\tilde{\mathbf f}_L}{(\lambda+2\mu)k^2}.
\]

The zero mode is set to zero. A nonzero mean load cannot be balanced by a static periodic stress field; the mean is removed only for the numerical periodic solve and is reported. A significant mean would invalidate the periodic-equilibrium assumption.

For exact discrete source balance, the support solver is driven by `-div(T_EM)` using the same periodic spectral derivative. The independent comparison with `J x B` is reported. In continuum magnetostatics these loads are equal.

### 4.3 Material stress-energy convention

With the stated `(-,+,+,+)` convention, the material contribution is represented as

\[
T^{mat}_{00}=\rho_{local} c^2+w_{el},\qquad T^{mat}_{0i}=0,
\qquad T^{mat}_{ij}=-\sigma_{ij},
\]

where `rho_local ~= rho0(1 - tr(epsilon))` is the first-order density change under volume strain, and the elastic strain-energy density is

\[
w_{el}=\frac12\sigma_{ij}\epsilon_{ij}.
\]

The total source supplied to the metric diagnostic is

\[
T^{total}_{\mu\nu}=T^{EM}_{\mu\nu}+T^{mat}_{\mu\nu}.
\]

Because the model is static and has zero momentum/energy flux (`T_0i=0`), the temporal component of flat-background conservation vanishes in this approximation. The solver checks the spatial flat-background conservation residual

\[
\partial_j(T^{EM}_{ij}+T^{mat}_{ij})\approx0.
\]

The result is conditional on this idealized periodic elastic-medium model. It does not include real coil geometry, clamps, contacts, finite boundaries, thermal stresses, material heterogeneity, magnetoresistance, Joule heating, or a fully coupled magneto-elastic constitutive model.

The homogeneous reference rest-energy density contributes a Fourier zero mode that is removed by the periodic Poisson solver. First-order local density perturbations from elastic volume strain are retained. Thus the metric perturbation remains a background-subtracted periodic-cell diagnostic, not the gravitational field of an isolated apparatus with its full rest mass and realistic boundaries.

## 5. Energy-condition diagnostics

The engine evaluates the principal pressures of the combined local-frame stress block and checks WEC, NEC, DEC and SEC under the zero-energy-flux local-frame assumption. These flags are **conditional** on the selected homogeneous elastic support medium and its assumed rest density. In particular, the large reference rest-energy density can dominate the support stresses. Passing these local checks does not prove that the source supports a moving warp metric or satisfies every condition required by a global spacetime solution.

## 6. Static linearized Einstein response

In harmonic gauge, the trace-reversed perturbation obeys

\[
\nabla^2\bar h_{\mu\nu}=-\frac{16\pi G}{c^4}T^{total}_{\mu\nu},
\]

and

\[
h_{\mu\nu}=\bar h_{\mu\nu}-\frac12\eta_{\mu\nu}\bar h,
\qquad \bar h=\eta^{\alpha\beta}\bar h_{\alpha\beta}.
\]

A periodic Fourier Poisson operator is used, with the zero mode removed. This is not an isolated, asymptotically-flat boundary condition. The harmonic-gauge divergence is reported. The source-conservation check is performed in the flat-background static approximation; this is not a nonlinear covariant Einstein-Maxwell-elasticity solution.

## 7. Curvature display proxy

The displayed curvature proxy is a coordinate-dependent norm of spatial second derivatives of `h_munu`. It has units `m^-2`, but it is not the Ricci scalar, Kretschmann scalar, or a fully constructed Riemann-tensor invariant.

## 8. First-order light deflection

The backend constructs the relevant linearized Christoffel terms and integrates the transverse change of an initially x-directed null ray along its zeroth-order straight path. This is a first-order weak-field/Born approximation, not a fully nonlinear geodesic solve in a time-dependent metric.

The ray integrator is regression-tested against a softened point-mass weak-lensing metric. The benchmark validates the ray-integration routine in that test regime; it does not prove that the magnetic-plus-elastic source is a realizable apparatus or a warp configuration.

## 9. Explicit scope boundary

The model answers a limited computational question: what static weak-field metric diagnostic and first-order optical response follow from a selected periodic magnetic field plus an idealized elastic support medium?

It does **not** solve a time-dependent magnetic pulse, a moving metric wall, a warp bubble, superluminal propagation, horizons, causal controllability, or end-to-end faster-than-light information transfer.

## 10. v0.3.1 source and ray audit diagnostics

The periodic metric solver removes the mean of each tensor component. Version 0.3.1 stores the removed 4x4 mean tensor explicitly and passes the mean-subtracted source to the linearized metric diagnostic. The full-source local-frame energy-condition flags are still calculated before mean subtraction; they must not be interpreted as energy-condition tests of the contrast source or as proof of a complete GR background solution.

The optical response is decomposed into EM and elastic-support source components because the first-order metric and Born ray response are linear in the source. These components are not independently conserved: the EM stress divergence is balanced by the support stress divergence only in the combined model. The support rest-density-contrast contribution is also provided as an algebraic diagnostic, not as a separate physical stress-energy tensor.

A conservative `1e-3` maximum-strain screen is reported to help flag cases where the small-strain elasticity approximation deserves additional scrutiny. This is a project reporting threshold, not a universal material limit.
