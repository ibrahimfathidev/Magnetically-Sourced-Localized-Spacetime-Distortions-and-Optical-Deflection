from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get('/api/health')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'
    assert response.json()['engine_version'] == '0.3.1'


def test_simulation_endpoint_returns_scientific_diagnostics():
    response = client.post('/api/simulate', json={
        'peak_field_t': 1.0,
        'sigma_m': 0.25,
        'impact_ratio': 0.8,
        'grid_size': 24,
        'support_young_modulus_pa': 200000000000.0,
        'support_poisson_ratio': 0.30,
        'support_mass_density_kg_m3': 7800.0,
        'box_factor': 8.0,
    })
    assert response.status_code == 200
    body = response.json()
    assert body['physical_results']['integrated_magnetic_energy_J'] > 0
    assert body['physical_results']['max_abs_metric_perturbation'] >= 0
    assert body['diagnostics']['support_equilibrium_residual_relative'] < 1e-8
    assert body['diagnostics']['total_flat_background_source_conservation_relative'] < 1e-8
    assert 'support' in body
    assert 'ray_points' in body['ray']


def test_simulation_endpoint_rejects_out_of_range_input():
    response = client.post('/api/simulate', json={'peak_field_t': 1000.0})
    assert response.status_code == 422
