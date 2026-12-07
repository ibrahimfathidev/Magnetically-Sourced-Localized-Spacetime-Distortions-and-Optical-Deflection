"""Periodic linear-elastic support model for current-carrying magnetic media.

The module solves a static, homogeneous, isotropic, small-strain elasticity
problem on a periodic 3-D cell.  It is an explicit constitutive toy model, not a
coil design or a general magneto-elastic finite-element solver.

Conventions:
- Cauchy stress is tension-positive: sigma = lambda tr(epsilon) I + 2 mu epsilon.
- Mechanical equilibrium is div(sigma) + f = 0, where f is the force density
  acting on the support medium.
- In the (-,+,+,+) stress-energy convention used by the engine, the spatial
  material stress components are T_material^{ij} = -sigma_Cauchy^{ij}.

The solver requires zero net force in a periodic cell. Any tiny numerical mean
is removed from the load and reported; a significant mean force means that a
periodic static equilibrium without external supports does not exist. Material
mass density is updated to first order as rho ~= rho0(1 - tr(epsilon)).
"""
from __future__ import annotations

from typing import Any

import numpy as np

C = 299_792_458.0


def _wave_numbers(n: int, dx: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    k = 2.0 * np.pi * np.fft.fftfreq(n, d=dx)
    # For an even-sized real FFT grid, the Nyquist derivative is not representable
    # as a real-valued collocated derivative. Set that single mode to zero.
    if n % 2 == 0:
        k[n // 2] = 0.0
    return tuple(np.meshgrid(k, k, k, indexing="ij"))  # type: ignore[return-value]


def spectral_derivative(a: np.ndarray, axis: int, dx: float) -> np.ndarray:
    """Periodic Fourier derivative for a real scalar field."""
    n = a.shape[axis]
    k = 2.0 * np.pi * np.fft.fftfreq(n, d=dx)
    if n % 2 == 0:
        k[n // 2] = 0.0
    shape = [1] * a.ndim
    shape[axis] = n
    derivative_hat = 1j * k.reshape(shape) * np.fft.fftn(a)
    return np.fft.ifftn(derivative_hat).real


def _divergence_symmetric_tensor(stress: np.ndarray, dx: float) -> np.ndarray:
    """Return div(sigma)_i = partial_j sigma_ij for shape (3,3,N,N,N)."""
    out = np.zeros((3,) + stress.shape[2:], dtype=np.float64)
    for i in range(3):
        for j in range(3):
            out[i] += spectral_derivative(stress[i, j], j, dx)
    return out


def solve_periodic_elastic_support(
    force_density_n_m3: np.ndarray,
    dx_m: float,
    young_modulus_pa: float = 200.0e9,
    poisson_ratio: float = 0.30,
    mass_density_kg_m3: float = 7800.0,
) -> dict[str, Any]:
    """Find the minimum-periodic-displacement linear-elastic response.

    Solves the Navier-Cauchy equilibrium equation in Fourier space:

        div(sigma) + f = 0
        sigma = lambda tr(epsilon) I + 2 mu epsilon
        epsilon = sym(grad(u))

    The input force is assumed to have zero spatial mean. Its mean is removed
    for the periodic solve and returned as a diagnostic. The medium fills the
    periodic cell and is homogeneous/isotropic; actual coil geometry, clamps,
    contacts, thermal effects and finite boundaries are not represented.
    """
    force = np.asarray(force_density_n_m3, dtype=np.float64)
    if force.ndim != 4 or force.shape[0] != 3 or force.shape[1] != force.shape[2] or force.shape[2] != force.shape[3]:
        raise ValueError("force_density_n_m3 must have shape (3, N, N, N)")
    if not np.all(np.isfinite(force)):
        raise ValueError("force_density_n_m3 must contain only finite values")
    if dx_m <= 0.0 or not np.isfinite(dx_m):
        raise ValueError("dx_m must be finite and positive")
    if young_modulus_pa <= 0.0 or not np.isfinite(young_modulus_pa):
        raise ValueError("young_modulus_pa must be finite and positive")
    if not (-0.49 < poisson_ratio < 0.49):
        raise ValueError("poisson_ratio must be between -0.49 and 0.49")
    if mass_density_kg_m3 <= 0.0 or not np.isfinite(mass_density_kg_m3):
        raise ValueError("mass_density_kg_m3 must be finite and positive")

    n = force.shape[1]
    mean_force = np.mean(force, axis=(1, 2, 3))
    force_centered = force - mean_force[:, None, None, None]

    lam = young_modulus_pa * poisson_ratio / ((1.0 + poisson_ratio) * (1.0 - 2.0 * poisson_ratio))
    mu = young_modulus_pa / (2.0 * (1.0 + poisson_ratio))
    kx, ky, kz = _wave_numbers(n, dx_m)
    k_components = (kx, ky, kz)
    k2 = kx*kx + ky*ky + kz*kz
    nonzero = k2 > 0.0

    force_hat = np.fft.fftn(force_centered, axes=(1, 2, 3))
    k_dot_f = kx*force_hat[0] + ky*force_hat[1] + kz*force_hat[2]
    displacement_hat = np.zeros_like(force_hat, dtype=np.complex128)

    # Helmholtz decomposition: transverse and longitudinal elastic responses.
    for i, ki in enumerate(k_components):
        force_longitudinal = np.zeros_like(force_hat[i])
        force_longitudinal[nonzero] = (
            ki[nonzero] * k_dot_f[nonzero] / k2[nonzero]
        )
        force_transverse = force_hat[i] - force_longitudinal
        displacement_hat[i, nonzero] = (
            force_transverse[nonzero] / (mu * k2[nonzero])
            + force_longitudinal[nonzero] / ((lam + 2.0*mu) * k2[nonzero])
        )

    displacement = np.fft.ifftn(displacement_hat, axes=(1, 2, 3)).real
    displacement_gradient = np.zeros((3, 3, n, n, n), dtype=np.float64)
    for i in range(3):
        for j, kj in enumerate(k_components):
            displacement_gradient[i, j] = np.fft.ifftn(
                1j * kj * displacement_hat[i]
            ).real

    strain = 0.5 * (displacement_gradient + displacement_gradient.swapaxes(0, 1))
    strain_trace = np.einsum("ii...->...", strain)
    cauchy_stress = np.zeros_like(strain)
    for i in range(3):
        for j in range(3):
            cauchy_stress[i, j] = (
                (lam * strain_trace if i == j else 0.0)
                + 2.0 * mu * strain[i, j]
            )

    divergence_stress = _divergence_symmetric_tensor(cauchy_stress, dx_m)
    equilibrium_residual = divergence_stress + force_centered
    force_norm = np.sqrt(np.sum(force_centered*force_centered, axis=0))
    residual_norm = np.sqrt(np.sum(equilibrium_residual*equilibrium_residual, axis=0))
    max_force = float(np.max(force_norm))
    max_residual = float(np.max(residual_norm))
    relative_residual = max_residual / max(max_force, np.finfo(float).tiny)

    # Elastic strain-energy density: 1/2 sigma:epsilon, in J/m^3.
    strain_energy_density = 0.5 * np.einsum("ij...,ij...->...", cauchy_stress, strain)
    strain_energy_density = np.maximum(strain_energy_density, 0.0)

    # Stress-energy tensor for the material in a local orthonormal frame.
    # T_ij = -sigma_Cauchy_ij for the stated (-,+,+,+) convention.
    material_T = np.zeros((4, 4, n, n, n), dtype=np.float64)
    # First-order mass conservation in the deformed continuum: rho ~= rho0(1-tr(epsilon)).
    # The reference density is uniform; its spatial perturbation follows compression/expansion.
    local_mass_density = mass_density_kg_m3 * (1.0 - strain_trace)
    if np.min(local_mass_density) <= 0.0:
        raise ValueError("elastic strain is too large for the first-order density approximation")
    material_T[0, 0] = local_mass_density*C*C + strain_energy_density
    material_T[1:4, 1:4] = -cauchy_stress

    return {
        "displacement_m": displacement,
        "strain": strain,
        "cauchy_stress_pa": cauchy_stress,
        "material_stress_energy": material_T,
        "strain_energy_density_j_m3": strain_energy_density,
        "local_mass_density_kg_m3": local_mass_density,
        "force_density_centered_n_m3": force_centered,
        "force_density_mean_n_m3": mean_force,
        "divergence_cauchy_stress_n_m3": divergence_stress,
        "equilibrium_residual_n_m3": equilibrium_residual,
        "diagnostics": {
            "young_modulus_pa": float(young_modulus_pa),
            "poisson_ratio": float(poisson_ratio),
            "mass_density_kg_m3": float(mass_density_kg_m3),
            "lame_lambda_pa": float(lam),
            "shear_modulus_pa": float(mu),
            "max_displacement_m": float(np.max(np.sqrt(np.sum(displacement**2, axis=0)))),
            "max_abs_strain": float(np.max(np.abs(strain))),
            "max_cauchy_stress_pa": float(np.max(np.sqrt(np.sum(cauchy_stress**2, axis=(0, 1))))),
            "max_strain_energy_density_j_m3": float(np.max(strain_energy_density)),
            "min_local_mass_density_kg_m3": float(np.min(local_mass_density)),
            "mean_local_mass_density_kg_m3": float(np.mean(local_mass_density)),
            "max_local_mass_density_kg_m3": float(np.max(local_mass_density)),
            "max_force_density_n_m3": max_force,
            "max_equilibrium_residual_n_m3": max_residual,
            "relative_equilibrium_residual": float(relative_residual),
            "mean_force_density_vector_n_m3": [float(v) for v in mean_force],
            "relative_mean_force": float(np.linalg.norm(mean_force) / max(max_force, np.finfo(float).tiny)),
            "periodic_static_equilibrium": bool(relative_residual < 1e-8 and np.linalg.norm(mean_force) <= 1e-8*max(max_force, 1e-30)),
            "constitutive_model": "homogeneous isotropic linear elasticity; small strain; periodic cell",
        },
    }
