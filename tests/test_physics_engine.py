import numpy as np

from backend.physics_engine import (
    C,
    G,
    SimulationConfig,
    build_localized_magnetic_field,
    electromagnetic_stress_energy,
    point_mass_weak_lensing_reference,
    run_simulation,
    trace_null_ray_weak_field,
)


def test_magnetic_field_is_divergence_free_with_periodic_spectral_derivatives():
    cfg = SimulationConfig(grid_size=40)
    field = build_localized_magnetic_field(cfg)
    peak = np.max(field["Bmag"])
    relative = np.max(np.abs(field["divB"])) / (peak / field["dx"])
    assert relative < 1e-10


def test_magnetic_energy_scales_quadratically_with_field_amplitude():
    one = run_simulation(SimulationConfig(peak_field_t=1.0, grid_size=24))
    two = run_simulation(SimulationConfig(peak_field_t=2.0, grid_size=24))
    e1 = one["physical_results"]["integrated_magnetic_energy_J"]
    e2 = two["physical_results"]["integrated_magnetic_energy_J"]
    assert np.isclose(e2 / e1, 4.0, rtol=1e-10)


def test_classical_magnetic_maxwell_tensor_has_nonnegative_nec():
    field = build_localized_magnetic_field(SimulationConfig(grid_size=24))
    t = electromagnetic_stress_energy(field["B"])
    bx, by, bz = field["B"]
    b2 = bx*bx + by*by + bz*bz
    # For a pure magnetic field and unit spatial direction n,
    # T_μν k^μ k^ν = (B² - (B.n)²)/mu0 >= 0.
    n = np.array([1.0, 0.0, 0.0])
    nec = t[0, 0] + n[0]**2*t[1, 1] + n[1]**2*t[2, 2] + n[2]**2*t[3, 3]
    assert np.min(nec) >= -1e-12
    assert np.all(t[0, 0] >= 0.0)
    assert np.min(b2) >= 0.0


def test_default_simulation_is_weak_field_and_reports_elastic_support():
    result = run_simulation(SimulationConfig())
    physics = result["physical_results"]
    diagnostics = result["diagnostics"]
    assert physics["max_abs_metric_perturbation"] < 1e-20
    assert physics["beam_deflection_rad"] >= 0.0
    assert diagnostics["support_equilibrium_residual_relative"] < 1e-8
    assert diagnostics["total_flat_background_source_conservation_relative"] < 1e-8
    assert "linear-elastic support model" in diagnostics["metric_status"]


def test_weak_field_ray_solver_matches_point_mass_lensing_limit():
    # Synthetic weak Schwarzschild/Newtonian metric used only as a numerical
    # regression benchmark for the ray integrator, not as an engine source.
    n = 120
    length = 30.0
    dx = length / n
    axis = (np.arange(n) - n/2) * dx
    x, y, z = np.meshgrid(axis, axis, axis, indexing="ij")
    mass = 1.0e20
    softening = 0.08
    phi = -G*mass/np.sqrt(x*x + y*y + z*z + softening**2)
    h_scalar = -2.0*phi/(C*C)
    h = np.zeros((4, 4, n, n, n), dtype=np.float64)
    h[0, 0] = h_scalar
    for i in range(1, 4):
        h[i, i] = h_scalar
    b = 1.0
    actual = trace_null_ray_weak_field(h, axis, dx, b, samples=1200)["deflection_rad"]
    expected = 4.0*G*mass*b/(C*C*(b*b+softening**2))
    assert np.isclose(actual, expected, rtol=0.08, atol=0.0)


def test_point_mass_reference_formula():
    assert point_mass_weak_lensing_reference(1.0e20, 1.0) > 0.0


def test_elastic_support_balances_magnetic_load_and_is_small_strain():
    result = run_simulation(SimulationConfig(grid_size=24))
    p = result["physical_results"]
    d = result["diagnostics"]
    assert d["support_equilibrium_residual_relative"] < 1e-8
    assert d["total_flat_background_source_conservation_relative"] < 1e-8
    assert p["max_support_displacement_m"] > 0.0
    assert p["max_support_cauchy_stress_Pa"] > 0.0
    assert p["max_support_strain"] < 1e-3
    assert p["support_local_mass_density_min_kg_m3"] > 0.0
    assert p["support_local_mass_density_max_kg_m3"] >= p["support_local_mass_density_min_kg_m3"]
    assert np.isclose(p["support_local_mass_density_mean_kg_m3"], 7800.0, rtol=1e-10)
    assert p["total_source_wec_satisfied"] is True
    assert p["total_source_nec_satisfied"] is True
    assert p["total_source_dec_satisfied"] is True


def test_lorentz_force_matches_negative_em_stress_divergence():
    result = run_simulation(SimulationConfig(grid_size=24))
    err = result["diagnostics"]["lorentz_force_vs_EM_stress_divergence_relative_error"]
    assert err < 0.02


def test_support_material_parameters_are_validated():
    with np.testing.assert_raises(ValueError):
        SimulationConfig(support_poisson_ratio=0.5).validate()
    with np.testing.assert_raises(ValueError):
        SimulationConfig(support_young_modulus_pa=-1.0).validate()


def test_maxwell_nec_for_many_null_directions():
    field = build_localized_magnetic_field(SimulationConfig(grid_size=24))
    t = electromagnetic_stress_energy(field["B"])
    rng = np.random.default_rng(20261122)
    directions = rng.normal(size=(32, 3))
    directions /= np.linalg.norm(directions, axis=1)[:, None]
    for direction in directions:
        contraction = t[0, 0].copy()
        for i in range(3):
            for j in range(3):
                contraction += direction[i] * direction[j] * t[i+1, j+1]
        scale = max(float(np.max(np.abs(t[0, 0]))), 1.0)
        assert np.min(contraction) >= -1e-12 * scale


def test_optical_source_decomposition_is_additive_and_transparent():
    result = run_simulation(SimulationConfig(grid_size=24))
    p = result["physical_results"]
    d = result["diagnostics"]
    assert d["beam_deflection_decomposition_vector_residual_rad"] <= max(
        p["beam_deflection_rad"] * 1e-8, 1e-45
    )
    assert p["beam_deflection_support_only_rad"] > 1e6 * p["beam_deflection_em_only_rad"]
    assert "before periodic mean subtraction" in d["energy_conditions_scope_note"]
    assert d["metric_source_T00_max_abs_contrast_J_m3"] > 0.0


def test_small_strain_reporting_screen_flags_large_strain_case():
    result = run_simulation(SimulationConfig(peak_field_t=100.0, grid_size=24))
    p = result["physical_results"]
    assert p["max_support_strain"] > p["small_strain_screen_limit"]
    assert p["small_strain_screen_pass"] is False


def test_ray_deflection_reverses_under_impact_parameter_sign():
    from backend.physics_engine import (
        _spatial_stress_divergence,
        linearized_metric_from_source,
        trace_null_ray_weak_field,
    )
    from backend.elastic_support import solve_periodic_elastic_support

    cfg = SimulationConfig(grid_size=24)
    field = build_localized_magnetic_field(cfg)
    t_em = electromagnetic_stress_energy(field["B"])
    support_force = -_spatial_stress_divergence(t_em, field["dx"])
    support = solve_periodic_elastic_support(
        support_force,
        field["dx"],
        cfg.support_young_modulus_pa,
        cfg.support_poisson_ratio,
        cfg.support_mass_density_kg_m3,
    )
    h, _ = linearized_metric_from_source(t_em + support["material_stress_energy"], field["dx"])
    b = 0.5 * cfg.sigma_m
    plus = trace_null_ray_weak_field(h, field["axis"], field["dx"], b, sigma_m=cfg.sigma_m)
    minus = trace_null_ray_weak_field(h, field["axis"], field["dx"], -b, sigma_m=cfg.sigma_m)
    assert np.isclose(plus["direction_y"], -minus["direction_y"], rtol=1e-6, atol=1e-45)
    assert np.isclose(plus["deflection_rad"], minus["deflection_rad"], rtol=1e-6, atol=1e-45)
