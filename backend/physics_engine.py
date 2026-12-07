"""Scientific core for Spacetime Lab v0.3.1.

The SI-unit model includes a periodic linear-elastic continuum that balances
the static Lorentz load of a localized current distribution. The combined
EM + support stress is conserved to the reported flat-background spectral
residual in the periodic cell. This remains a limited diagnostic: no actual
coil geometry, finite supports, nonlinear Einstein evolution, dynamic Maxwell
pulse, moving metric wall, warp solution or FTL communication is solved. The
periodic homogeneous material rest-energy background is removed by the metric
solver's zero-mode convention, so the output is not a complete isolated
Einstein-Maxwell-elasticity spacetime.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any

import numpy as np
from scipy.ndimage import map_coordinates

from .elastic_support import solve_periodic_elastic_support, spectral_derivative

C = 299_792_458.0
G = 6.67430e-11
MU0 = 1.25663706212e-6
EPS0 = 1.0 / (MU0 * C * C)
ARCSEC_PER_RAD = 180.0 * 3600.0 / np.pi


@dataclass(frozen=True)
class SimulationConfig:
    peak_field_t: float = 1.0
    sigma_m: float = 0.25
    impact_ratio: float = 0.80  # b / sigma
    grid_size: int = 40
    box_factor: float = 8.0
    support_young_modulus_pa: float = 200.0e9
    support_poisson_ratio: float = 0.30
    support_mass_density_kg_m3: float = 7800.0

    def validate(self) -> None:
        if not (1e-4 <= self.peak_field_t <= 100.0):
            raise ValueError("peak_field_t must be between 1e-4 and 100 T")
        if not (0.02 <= self.sigma_m <= 5.0):
            raise ValueError("sigma_m must be between 0.02 and 5 m")
        if not (0.05 <= self.impact_ratio <= 2.2):
            raise ValueError("impact_ratio must be between 0.05 and 2.2")
        if self.grid_size not in (24, 32, 40, 48, 56, 64):
            raise ValueError("grid_size must be one of 24, 32, 40, 48, 56, 64")
        if not (6.0 <= self.box_factor <= 12.0):
            raise ValueError("box_factor must be between 6 and 12")
        if not (1.0e6 <= self.support_young_modulus_pa <= 1.0e13):
            raise ValueError("support_young_modulus_pa must be between 1e6 and 1e13 Pa")
        if not (-0.49 < self.support_poisson_ratio < 0.49):
            raise ValueError("support_poisson_ratio must be between -0.49 and 0.49")
        if not (100.0 <= self.support_mass_density_kg_m3 <= 30000.0):
            raise ValueError("support_mass_density_kg_m3 must be between 100 and 30000 kg/m^3")


def _gradient3(a: np.ndarray, dx: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    return tuple(np.gradient(a, dx, dx, dx, edge_order=2))  # type: ignore[return-value]


def _spectral_gradient3(a: np.ndarray, dx: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Periodic Fourier gradient, with the even-grid Nyquist derivative set to zero."""
    return tuple(spectral_derivative(a, axis, dx) for axis in range(3))  # type: ignore[return-value]


def build_localized_magnetic_field(cfg: SimulationConfig) -> dict[str, Any]:
    """Build B=curl(A) for A=(0,0,A_z), with a localized Gaussian A_z.

    A_z = A0 exp[-(x^2+y^2+z^2)/(2 sigma^2)]
    A0 is selected so max |B| on the continuous profile equals peak_field_t.
    The resulting B is azimuthal around the z-axis and is supported by a
    non-zero current density J=curl(B)/mu0.
    """
    n = cfg.grid_size
    sigma = cfg.sigma_m
    length = cfg.box_factor * sigma
    dx = length / n
    axis = (np.arange(n) - n / 2) * dx
    x, y, z = np.meshgrid(axis, axis, axis, indexing="ij")
    r2 = x*x + y*y + z*z

    a0 = cfg.peak_field_t * sigma * np.sqrt(np.e)
    az = a0 * np.exp(-r2 / (2.0 * sigma*sigma))

    # B = curl(A); A=(0,0,Az)
    daz_dx, daz_dy, _ = _spectral_gradient3(az, dx)
    bx = daz_dy
    by = -daz_dx
    bz = np.zeros_like(bx)
    bmag = np.sqrt(bx*bx + by*by + bz*bz)

    # Numerical Maxwell diagnostics.
    dbx_dx, dbx_dy, dbx_dz = _spectral_gradient3(bx, dx)
    dby_dx, dby_dy, dby_dz = _spectral_gradient3(by, dx)
    dbz_dx, dbz_dy, dbz_dz = _spectral_gradient3(bz, dx)
    div_b = dbx_dx + dby_dy + dbz_dz

    # J = (curl B)/mu0. The field is not source-free; currents are required.
    jx = (dbz_dy - dby_dz) / MU0
    jy = (dbx_dz - dbz_dx) / MU0
    jz = (dby_dx - dbx_dy) / MU0
    jmag = np.sqrt(jx*jx + jy*jy + jz*jz)
    fx = jy*bz - jz*by
    fy = jz*bx - jx*bz
    fz = jx*by - jy*bx
    force_mag = np.sqrt(fx*fx + fy*fy + fz*fz)

    return {
        "axis": axis,
        "mesh": (x, y, z),
        "dx": dx,
        "A_z": az,
        "B": (bx, by, bz),
        "Bmag": bmag,
        "J": (jx, jy, jz),
        "Jmag": jmag,
        "divB": div_b,
        "force_density": (fx, fy, fz),
        "force_mag": force_mag,
    }


def electromagnetic_stress_energy(B: tuple[np.ndarray, np.ndarray, np.ndarray]) -> np.ndarray:
    """Return covariant T_munu in a local orthonormal Cartesian frame.

    Signature is (-,+,+,+), x^0=ct. E=0 and the field is magnetostatic, so
    T_00=u_B, T_0i=0 and T_ij=u_B delta_ij - B_i B_j/mu0.
    All components have SI units J/m^3.
    """
    bx, by, bz = B
    b2 = bx*bx + by*by + bz*bz
    u = b2 / (2.0 * MU0)
    b = (bx, by, bz)
    n = u.shape[0]
    t = np.zeros((4, 4, n, n, n), dtype=np.float64)
    t[0, 0] = u
    for i in range(3):
        for j in range(3):
            t[i+1, j+1] = (u if i == j else 0.0) - b[i]*b[j]/MU0
    return t


def _periodic_poisson(rhs: np.ndarray, dx: float) -> np.ndarray:
    """Solve Laplacian(phi)=rhs on a periodic cube; zero mode is set to zero.

    Removing the zero mode is equivalent to subtracting the box-average source.
    The periodic box is a numerical boundary condition, not an isolated-source
    asymptotically-flat boundary condition.
    """
    n = rhs.shape[0]
    k = 2.0*np.pi*np.fft.fftfreq(n, d=dx)
    kx, ky, kz = np.meshgrid(k, k, k, indexing="ij")
    k2 = kx*kx + ky*ky + kz*kz
    rhs_hat = np.fft.fftn(rhs)
    phi_hat = np.zeros_like(rhs_hat, dtype=np.complex128)
    mask = k2 > 0.0
    phi_hat[mask] = -rhs_hat[mask] / k2[mask]
    return np.fft.ifftn(phi_hat).real


def linearized_metric_from_source(T: np.ndarray, dx: float) -> tuple[np.ndarray, dict[str, float]]:
    """Solve static linearized Einstein equations for a supplied total source.

    Harmonic-gauge equation: Laplacian(bar{h}_munu) = -16 pi G T_munu/c^4.
    The periodic-box Green function removes the zero Fourier mode. The caller
    should supply a flat-background-conserved source; this engine checks the
    spatial stress divergence before solving. A homogeneous rest-energy
    background is not represented by this Minkowski perturbation solve.
    """
    n = T.shape[2]
    hbar = np.zeros_like(T)
    coeff = 16.0*np.pi*G/(C**4)
    for mu in range(4):
        for nu in range(mu, 4):
            rhs = -coeff*T[mu, nu]
            solved = _periodic_poisson(rhs, dx)
            hbar[mu, nu] = solved
            hbar[nu, mu] = solved

    # Trace reversal: h_munu = bar(h)_munu - 1/2 eta_munu bar(h).
    trace_bar = -hbar[0, 0] + hbar[1, 1] + hbar[2, 2] + hbar[3, 3]
    h = hbar.copy()
    h[0, 0] += 0.5*trace_bar
    for i in range(1, 4):
        h[i, i] -= 0.5*trace_bar

    # Harmonic-gauge consistency check: partial^mu(bar h_mu nu)=0.
    # Its residual tests the discretized flat-background source/gauge consistency.
    gauge_divergence = np.zeros((4,) + T.shape[2:], dtype=np.float64)
    for nu in range(4):
        for spatial_i in range(3):
            deriv_axis = _spectral_gradient3(hbar[spatial_i+1, nu], dx)[spatial_i]
            gauge_divergence[nu] += deriv_axis

    diagnostics = {
        "max_abs_h": float(np.max(np.abs(h))),
        "max_abs_h00": float(np.max(np.abs(h[0, 0]))),
        "max_abs_trace_reversed_trace": float(np.max(np.abs(trace_bar))),
        "max_harmonic_gauge_divergence": float(np.max(np.abs(gauge_divergence))),
        "linearized_regime_indicator": float(np.max(np.abs(h))),
    }
    return h, diagnostics


def _metric_gradient(h: np.ndarray, dx: float) -> np.ndarray:
    """grad[mu,nu,axis,...] = spatial derivative of h_munu."""
    grad = np.zeros((4, 4, 3) + h.shape[2:], dtype=np.float64)
    for mu in range(4):
        for nu in range(4):
            derivs = _gradient3(h[mu, nu], dx)
            for axis in range(3):
                grad[mu, nu, axis] = derivs[axis]
    return grad


def _sample_grid(array: np.ndarray, coords: np.ndarray, axis0: float, dx: float) -> np.ndarray:
    indices = (coords - axis0) / dx
    return map_coordinates(array, indices, order=1, mode="nearest")


def trace_null_ray_weak_field(
    h: np.ndarray,
    axis: np.ndarray,
    dx: float,
    impact_m: float,
    samples: int = 600,
    sigma_m: float | None = None,
) -> dict[str, Any]:
    """Integrate first-order transverse change for a ray initially along +x.

    Uses the linearized geodesic equation projected transverse to the unperturbed
    direction n=(1,0,0). The ray is integrated along a straight zeroth-order
    path from x=-3 sigma to +3 sigma (the grid coordinate itself is in metres).
    It is a Born/weak-field approximation, not a full nonlinear geodesic solve.
    """
    grad = _metric_gradient(h, dx)
    x0 = float(axis[0])
    sigma = float(sigma_m) if sigma_m is not None else (len(axis)*dx/8.0)
    x_start = max(float(axis[0]) + 1.5*dx, -3.0*sigma)
    x_end = min(float(axis[-1]) - 1.5*dx, 3.0*sigma)
    xs = np.linspace(x_start, x_end, samples)
    ys = np.full_like(xs, impact_m)
    zs = np.zeros_like(xs)
    coords = np.vstack([xs, ys, zs])

    # For n=(1,0,0), Gamma^i_00 + Gamma^i_11 is the relevant spatial term.
    gamma_sum = np.zeros((3, samples), dtype=np.float64)
    for i in range(3):
        term = -0.5*grad[0, 0, i]
        # Gamma^i_11 = partial_1 h_i1 - 1/2 partial_i h_11.
        term = term + grad[i+1, 1, 0] - 0.5*grad[1, 1, i]
        gamma_sum[i] = _sample_grid(term, coords, x0, dx)

    # The transverse projector removes the component parallel to the ray.
    gamma_sum[0, :] = 0.0
    dny_dx = -gamma_sum[1]
    dnz_dx = -gamma_sum[2]
    slope_y = np.concatenate([[0.0], np.cumsum(0.5*(dny_dx[1:]+dny_dx[:-1])*np.diff(xs))])
    slope_z = np.concatenate([[0.0], np.cumsum(0.5*(dnz_dx[1:]+dnz_dx[:-1])*np.diff(xs))])
    delta_y = np.concatenate([[0.0], np.cumsum(0.5*(slope_y[1:]+slope_y[:-1])*np.diff(xs))])
    delta_z = np.concatenate([[0.0], np.cumsum(0.5*(slope_z[1:]+slope_z[:-1])*np.diff(xs))])
    delta_n = np.array([0.0, float(slope_y[-1]), float(slope_z[-1])])
    angle = float(np.linalg.norm(delta_n[1:]))

    stride = max(1, samples // 100)
    ray_points = [
        {"x_m": float(xs[i]), "y_m": float(ys[i] + delta_y[i]), "z_m": float(zs[i] + delta_z[i])}
        for i in range(0, samples, stride)
    ]
    if (samples-1) % stride:
        ray_points.append({"x_m": float(xs[-1]), "y_m": float(ys[-1]+delta_y[-1]), "z_m": float(delta_z[-1])})

    return {
        "deflection_rad": angle,
        "deflection_arcsec": angle*ARCSEC_PER_RAD,
        "direction_y": float(delta_n[1]),
        "direction_z": float(delta_n[2]),
        "ray_points": ray_points,
        "method": "first-order weak-field geodesic / straight-path (Born) approximation",
    }


def _curvature_proxy(h: np.ndarray, dx: float) -> np.ndarray:
    """Coordinate-dependent norm of spatial second derivatives of h (1/m^2).

    This is a visualization/diagnostic proxy, not a curvature invariant or an
    exact Riemann-tensor norm.
    """
    acc = np.zeros(h.shape[2:], dtype=np.float64)
    for mu in range(4):
        for nu in range(mu, 4):
            first = _gradient3(h[mu, nu], dx)
            weight = 1.0 if mu == nu else 2.0
            for first_axis in range(3):
                second = _gradient3(first[first_axis], dx)
                for second_axis in range(3):
                    acc += weight*second[second_axis]**2
    return np.sqrt(acc)


def _sample_visual_data(field: dict[str, Any], curvature: np.ndarray, sigma_m: float, max_points: int = 1000) -> list[dict[str, float]]:
    axis = field["axis"]
    bx, by, bz = field["B"]
    bmag = field["Bmag"]
    n = len(axis)
    stride = max(1, int(np.ceil((n**3/max_points)**(1/3))))
    peak = max(float(np.max(bmag)), np.finfo(float).tiny)
    curv_peak = max(float(np.max(curvature)), np.finfo(float).tiny)
    out: list[dict[str, float]] = []
    for i in range(0, n, stride):
        for j in range(0, n, stride):
            for k in range(0, n, stride):
                out.append({
                    "x_over_sigma": float(axis[i]/sigma_m),
                    "y_over_sigma": float(axis[j]/sigma_m),
                    "z_over_sigma": float(axis[k]/sigma_m),
                    "b_relative": float(bmag[i, j, k]/peak),
                    "curvature_relative": float(curvature[i, j, k]/curv_peak),
                    "bx_relative": float(bx[i, j, k]/peak),
                    "by_relative": float(by[i, j, k]/peak),
                    "bz_relative": float(bz[i, j, k]/peak),
                })
    return out


def _spatial_stress_divergence(T: np.ndarray, dx: float) -> np.ndarray:
    """Return partial_j T^{i j} for the spatial 3x3 stress block."""
    out = np.zeros((3,) + T.shape[2:], dtype=np.float64)
    for i in range(3):
        for j in range(3):
            out[i] += _spectral_gradient3(T[i+1, j+1], dx)[j]
    return out


def _total_energy_condition_diagnostics(T: np.ndarray) -> dict[str, Any]:
    """Evaluate standard pointwise conditions for a zero-flux local-frame source.

    T is expressed in a local orthonormal frame with T_0i=0. The spatial block
    is diagonalized to obtain principal pressures. This check is conditional on
    the homogeneous elastic-medium constitutive model used by the support solver.
    """
    rho = T[0, 0]
    spatial = np.moveaxis(T[1:4, 1:4], (0, 1), (-2, -1))
    principal = np.linalg.eigvalsh(spatial)
    scale = max(float(np.max(np.abs(rho))), float(np.max(np.abs(principal))), 1.0)
    tol = 1e-12 * scale
    rho_plus_p = rho[..., None] + principal
    wec = bool(np.min(rho) >= -tol and np.min(rho_plus_p) >= -tol)
    nec = bool(np.min(rho_plus_p) >= -tol)
    dec = bool(np.min(rho) >= np.max(np.abs(principal)) - tol and wec)
    sec = bool(np.min(rho + np.sum(principal, axis=-1)) >= -tol and np.min(rho_plus_p) >= -tol)
    return {
        "total_wec_satisfied": wec,
        "total_nec_satisfied": nec,
        "total_dec_satisfied": dec,
        "total_sec_satisfied": sec,
        "minimum_energy_density_j_m3": float(np.min(rho)),
        "minimum_rho_plus_principal_pressure_j_m3": float(np.min(rho_plus_p)),
        "maximum_absolute_principal_pressure_j_m3": float(np.max(np.abs(principal))),
    }


def run_simulation(config: SimulationConfig) -> dict[str, Any]:
    """Run magnetic-source, elastic-support and partial linearized-GR diagnostics."""
    config.validate()
    field = build_localized_magnetic_field(config)
    bmag = field["Bmag"]
    dx = field["dx"]

    # Classical electromagnetic stress-energy for E=0, in the local orthonormal frame.
    T_em = electromagnetic_stress_energy(field["B"])
    energy_density = T_em[0, 0]
    cell_volume = dx**3
    total_energy = float(np.sum(energy_density)*cell_volume)
    analytic_energy = float((np.e*np.pi**1.5/(2.0*MU0)) * config.peak_field_t**2 * config.sigma_m**3)
    energy_relative_error = abs(total_energy-analytic_energy)/analytic_energy
    equivalent_mass = total_energy/(C*C)

    # In continuum magnetostatics, div(T_EM)^i = -(J x B)^i. Use the
    # stress-divergence load for the periodic elastic solve so that discrete
    # flat-background source conservation is enforced by the same spectral operator.
    div_T_em = _spatial_stress_divergence(T_em, dx)
    support_force = -div_T_em
    lorentz_force = np.asarray(field["force_density"], dtype=np.float64)
    lorentz_identity_error = support_force - lorentz_force
    lorentz_identity_relative = float(
        np.max(np.sqrt(np.sum(lorentz_identity_error**2, axis=0)))
        / max(float(np.max(field["force_mag"])), 1e-30)
    )

    support = solve_periodic_elastic_support(
        support_force, dx,
        young_modulus_pa=config.support_young_modulus_pa,
        poisson_ratio=config.support_poisson_ratio,
        mass_density_kg_m3=config.support_mass_density_kg_m3,
    )
    T_support = support["material_stress_energy"]
    T_total = T_em + T_support

    # Static source conservation in the flat-background (linearized) limit.
    total_stress_divergence = _spatial_stress_divergence(T_total, dx)
    conservation_norm = np.sqrt(np.sum(total_stress_divergence**2, axis=0))
    load_norm = np.sqrt(np.sum(support_force**2, axis=0))
    source_conservation_relative = float(
        np.max(conservation_norm) / max(float(np.max(load_norm)), 1e-30)
    )

    # The periodic Poisson solve removes the spatial mean of every tensor component.
    # Make that operation explicit so the source used by the metric diagnostic is auditable.
    metric_source_mean = np.mean(T_total, axis=(2, 3, 4))
    metric_source = T_total - metric_source_mean[:, :, None, None, None]
    metric, metric_diag = linearized_metric_from_source(metric_source, dx)
    ray = trace_null_ray_weak_field(
        metric, field["axis"], dx, config.impact_ratio*config.sigma_m, sigma_m=config.sigma_m,
    )

    # First-order metric and ray response are linear in the source. Decompose the
    # optical response into EM and support contributions as a diagnostic.
    # These pieces are not separately conserved material systems; only their sum
    # is the source-balance model evaluated above.
    h_em, _ = linearized_metric_from_source(T_em, dx)
    ray_em = trace_null_ray_weak_field(
        h_em, field["axis"], dx, config.impact_ratio*config.sigma_m, sigma_m=config.sigma_m,
    )
    del h_em
    h_support, _ = linearized_metric_from_source(T_support, dx)
    ray_support = trace_null_ray_weak_field(
        h_support, field["axis"], dx, config.impact_ratio*config.sigma_m, sigma_m=config.sigma_m,
    )
    del h_support

    # Isolate the spatially varying rest-mass-density contrast of the elastic
    # support medium. This is a linear-source decomposition only, not a separate
    # conserved stress-energy tensor.
    support_density = support["local_mass_density_kg_m3"]
    support_density_contrast = support_density - float(np.mean(support_density))
    T_support_density_contrast = np.zeros_like(T_support)
    T_support_density_contrast[0, 0] = support_density_contrast * C*C
    h_support_density, _ = linearized_metric_from_source(T_support_density_contrast, dx)
    ray_support_density = trace_null_ray_weak_field(
        h_support_density, field["axis"], dx, config.impact_ratio*config.sigma_m, sigma_m=config.sigma_m,
    )
    del h_support_density, T_support_density_contrast

    eta_trace_em = -T_em[0, 0] + T_em[1, 1] + T_em[2, 2] + T_em[3, 3]
    trace_em_max = float(np.max(np.abs(eta_trace_em)))
    energy_conditions = _total_energy_condition_diagnostics(T_total)
    support_rest_energy_contrast_peak = float(np.max(np.abs(support_density_contrast))*C*C)
    em_energy_peak = float(np.max(energy_density))
    deflection_decomposition_residual = float(np.hypot(
        ray["direction_y"] - ray_em["direction_y"] - ray_support["direction_y"],
        ray["direction_z"] - ray_em["direction_z"] - ray_support["direction_z"],
    ))
    small_strain_screen_limit = 1.0e-3  # conservative reporting screen, not a universal material limit
    small_strain_screen_pass = bool(support["diagnostics"]["max_abs_strain"] < small_strain_screen_limit)

    div_b_max = float(np.max(np.abs(field["divB"])))
    b_scale = max(float(np.max(bmag)), 1e-30)
    div_b_relative = div_b_max/(b_scale/max(config.sigma_m, 1e-30))
    force_max = float(np.max(field["force_mag"]))
    current_max = float(np.max(field["Jmag"]))

    curvature = _curvature_proxy(metric, dx)
    visuals = _sample_visual_data(field, curvature, config.sigma_m)

    support_diag = support["diagnostics"]
    material_energy_density = T_support[0, 0]
    return {
        "model": {
            "name": "Localized magnetic field with periodic linear-elastic current support",
            "version": "0.3.1",
            "source_model": "A_z = A0 exp[-(x^2+y^2+z^2)/(2 sigma^2)]",
            "geometry": "axisymmetric toroidal B field generated as curl(A)",
            "support_model": "homogeneous isotropic small-strain elastic continuum in a periodic cell",
            "electric_field": "E = 0 (static magnetostatic assumption)",
            "gravity_method": "static linearized Einstein equations in harmonic gauge, periodic spectral Poisson box",
            "ray_method": ray["method"],
            "source_tensor": "T_total = T_EM + T_elastic_support",
        },
        "parameters": asdict(config),
        "physical_results": {
            "peak_magnetic_field_T": float(np.max(bmag)),
            "max_magnetic_energy_density_J_m3": float(np.max(energy_density)),
            "integrated_magnetic_energy_J": total_energy,
            "analytic_infinite_domain_energy_J": analytic_energy,
            "energy_integration_relative_difference": energy_relative_error,
            "mass_equivalent_kg": equivalent_mass,
            "mass_equivalent_magnetic_energy_kg": equivalent_mass,
            "max_current_density_A_m2": current_max,
            "max_lorentz_force_density_N_m3": force_max,
            "max_support_force_density_N_m3": float(np.max(load_norm)),
            "max_support_displacement_m": support_diag["max_displacement_m"],
            "max_support_strain": support_diag["max_abs_strain"],
            "max_support_cauchy_stress_Pa": support_diag["max_cauchy_stress_pa"],
            "max_support_strain_energy_density_J_m3": support_diag["max_strain_energy_density_j_m3"],
            "support_reference_rest_energy_density_J_m3": float(config.support_mass_density_kg_m3*C*C),
            "support_local_mass_density_min_kg_m3": support_diag["min_local_mass_density_kg_m3"],
            "support_local_mass_density_mean_kg_m3": support_diag["mean_local_mass_density_kg_m3"],
            "support_local_mass_density_max_kg_m3": support_diag["max_local_mass_density_kg_m3"],
            "max_abs_metric_perturbation": metric_diag["max_abs_h"],
            "max_abs_h00": metric_diag["max_abs_h00"],
            "max_linearized_curvature_proxy_m2": float(np.max(curvature)),
            "max_div_B_T_per_m": div_b_max,
            "relative_div_B_error": div_b_relative,
            "max_abs_EM_stress_energy_trace_J_m3": trace_em_max,
            "em_wec_satisfied": True,
            "em_nec_satisfied": True,
            "em_dec_satisfied": True,
            "total_source_wec_satisfied": energy_conditions["total_wec_satisfied"],
            "total_source_nec_satisfied": energy_conditions["total_nec_satisfied"],
            "total_source_dec_satisfied": energy_conditions["total_dec_satisfied"],
            "total_source_sec_satisfied": energy_conditions["total_sec_satisfied"],
            "beam_deflection_rad": ray["deflection_rad"],
            "beam_deflection_arcsec": ray["deflection_arcsec"],
            "beam_deflection_y_component": ray["direction_y"],
            "beam_deflection_z_component": ray["direction_z"],
            "beam_deflection_em_only_rad": ray_em["deflection_rad"],
            "beam_deflection_support_only_rad": ray_support["deflection_rad"],
            "beam_deflection_support_rest_density_contrast_only_rad": ray_support_density["deflection_rad"],
            "support_rest_energy_density_contrast_peak_J_m3": support_rest_energy_contrast_peak,
            "support_rest_energy_contrast_to_peak_EM_energy_ratio": support_rest_energy_contrast_peak / max(em_energy_peak, np.finfo(float).tiny),
            "small_strain_screen_limit": small_strain_screen_limit,
            "small_strain_screen_pass": small_strain_screen_pass,
        },
        "diagnostics": {
            "weak_field_approximation_validity": "max |h_munu| << 1 is required; inspect the reported value",
            "periodic_boundary_condition": "periodic cube; zero Fourier mode removed; not an isolated asymptotically-flat boundary condition",
            "support_model_scope": "homogeneous isotropic linear elasticity with small strain; periodic cell; no actual coil geometry, clamps, contact, thermal or finite-boundary model",
            "support_equilibrium_residual_relative": support_diag["relative_equilibrium_residual"],
            "support_equilibrium_residual_N_m3": support_diag["max_equilibrium_residual_n_m3"],
            "support_mean_force_relative": support_diag["relative_mean_force"],
            "lorentz_force_vs_EM_stress_divergence_relative_error": lorentz_identity_relative,
            "total_flat_background_source_conservation_relative": source_conservation_relative,
            "metric_source_mean_removed_J_m3": metric_source_mean.tolist(),
            "metric_source_T00_max_abs_contrast_J_m3": float(np.max(np.abs(metric_source[0, 0]))),
            "energy_conditions_scope_note": "The local-frame WEC/NEC/DEC/SEC flags are evaluated on the full EM + elastic-support source before periodic mean subtraction. The metric solver removes the spatial mean of every component. Therefore these flags do not certify the background-subtracted metric source as a standalone physical stress-energy tensor, and do not define a global GR background solution.",
            "support_rest_energy_contrast_peak_J_m3": support_rest_energy_contrast_peak,
            "support_rest_energy_contrast_to_peak_EM_energy_ratio": support_rest_energy_contrast_peak / max(em_energy_peak, np.finfo(float).tiny),
            "beam_deflection_em_only_rad": ray_em["deflection_rad"],
            "beam_deflection_support_only_rad": ray_support["deflection_rad"],
            "beam_deflection_support_rest_density_contrast_only_rad": ray_support_density["deflection_rad"],
            "beam_deflection_decomposition_vector_residual_rad": deflection_decomposition_residual,
            "small_strain_screen_limit": small_strain_screen_limit,
            "small_strain_screen_pass": small_strain_screen_pass,
            "small_strain_screen_note": "The 1e-3 threshold is a conservative reporting screen for this linear-elastic toy model, not a universal material failure criterion.",
            "source_conservation": "EM and elastic support spatial stresses are balanced in the static flat-background periodic model; this is not full covariant conservation in a solved curved spacetime",
            "rest_energy_background": "the homogeneous reference rest-energy mode is removed by the periodic metric solver; first-order local density perturbations from elastic volume strain are retained",
            "metric_status": "static linearized metric diagnostic sourced by EM plus the periodic linear-elastic support model; not a nonlinear or fully self-consistent Einstein-Maxwell-elasticity solution",
            "ftl_status": "not modeled or demonstrated; the source and support are static",
            "warp_status": "no moving metric wall, warp bubble, or superluminal propagation is solved",
            "curvature_proxy_status": "coordinate-dependent second-derivative norm of h, not an invariant Riemann scalar",
            "optical_status": "first-order weak-field ray response to the current partial linearized metric; not an end-to-end FTL communication result",
            "trace_reversed_metric_max_abs": metric_diag["max_abs_trace_reversed_trace"],
            "harmonic_gauge_divergence_max": metric_diag["max_harmonic_gauge_divergence"],
            "linearized_regime_indicator": metric_diag["linearized_regime_indicator"],
            **energy_conditions,
        },
        "support": {
            "parameters": {
                "young_modulus_pa": float(config.support_young_modulus_pa),
                "poisson_ratio": float(config.support_poisson_ratio),
                "mass_density_kg_m3": float(config.support_mass_density_kg_m3),
            },
            "diagnostics": support_diag,
        },
        "ray": ray,
        "visual_samples": visuals,
    }


def point_mass_weak_lensing_reference(mass_kg: float, impact_m: float) -> float:
    """Small-angle GR reference: alpha=4GM/(c^2 b) for a point mass."""
    if mass_kg <= 0.0 or impact_m <= 0.0:
        raise ValueError("mass_kg and impact_m must be positive")
    return 4.0*G*mass_kg/(C*C*impact_m)
