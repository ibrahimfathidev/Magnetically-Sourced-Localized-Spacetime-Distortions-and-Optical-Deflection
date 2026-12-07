const byId = (id) => document.getElementById(id);
let latestResult = null;

function sci(value, digits = 3) {
  if (!Number.isFinite(value)) return 'not finite';
  if (value === 0) return '0';
  return value.toExponential(digits);
}

function setText(id, text) {
  const element = byId(id);
  if (element) element.textContent = text;
}

function setDiag(id, text, kind = '') {
  const element = byId(id);
  if (!element) return;
  element.textContent = text;
  element.classList.remove('pass', 'warn');
  if (kind) element.classList.add(kind);
}

function showResult(data) {
  const p = data.physical_results;
  const d = data.diagnostics;
  setText('resultB', `${p.peak_magnetic_field_T.toFixed(4)}`);
  setText('resultEnergy', sci(p.integrated_magnetic_energy_J));
  setText('resultMass', sci(p.mass_equivalent_kg));
  setText('resultMetric', sci(p.max_abs_metric_perturbation));
  setText('resultDeflection', sci(p.beam_deflection_rad));
  setText('resultEMDeflection', sci(p.beam_deflection_em_only_rad));
  setText('resultSupportDeflection', sci(p.beam_deflection_support_only_rad));
  setText('resultArcsec', sci(p.beam_deflection_arcsec));
  setText('resultCurvature', sci(p.max_linearized_curvature_proxy_m2));
  setText('resultCurrent', sci(p.max_current_density_A_m2));
  setText('resultSupportStress', sci(p.max_support_cauchy_stress_Pa));
  setText('resultSupportStrain', sci(p.max_support_strain));
  setText('resultSupportDisplacement', sci(p.max_support_displacement_m));

  const divOk = p.relative_div_B_error < 1e-8;
  setDiag('resultDivB', `${sci(p.relative_div_B_error)} relative error · ${divOk ? 'PASS' : 'CHECK'}`, divOk ? 'pass' : 'warn');
  const supportOk = d.support_equilibrium_residual_relative < 1e-8;
  setDiag('resultSupportBalance', `${sci(d.support_equilibrium_residual_relative)} relative residual`, supportOk ? 'pass' : 'warn');
  const conservationOk = d.total_flat_background_source_conservation_relative < 1e-8;
  setDiag('resultSourceConservation', `${sci(d.total_flat_background_source_conservation_relative)} · flat-background periodic check`, conservationOk ? 'pass' : 'warn');
  const lorentzOk = d.lorentz_force_vs_EM_stress_divergence_relative_error < 0.02;
  setDiag('resultLorentzIdentity', `${(d.lorentz_force_vs_EM_stress_divergence_relative_error * 100).toFixed(3)}% mismatch`, lorentzOk ? 'pass' : 'warn');
  const energyOk = p.total_source_wec_satisfied && p.total_source_nec_satisfied && p.total_source_dec_satisfied && p.total_source_sec_satisfied;
  setDiag('resultEnergyConditions', energyOk ? 'PASS · full source before periodic mean subtraction only' : 'CHECK · one or more full-source conditions fail', energyOk ? 'pass' : 'warn');
  setDiag('resultSupportMassContrast', `${sci(d.support_rest_energy_contrast_to_peak_EM_energy_ratio)} × peak EM energy density`, 'warn');
  setDiag('resultSmallStrain', p.small_strain_screen_pass ? `PASS · max strain ${sci(p.max_support_strain)}` : `CHECK · max strain ${sci(p.max_support_strain)} exceeds reporting screen`, p.small_strain_screen_pass ? 'pass' : 'warn');
  setDiag('resultDeflectionDecomp', sci(d.beam_deflection_decomposition_vector_residual_rad) + ' rad', d.beam_deflection_decomposition_vector_residual_rad < 1e-20 ? 'pass' : 'warn');
  setDiag('resultGauge', sci(d.harmonic_gauge_divergence_max) + ' · linearized periodic source', d.harmonic_gauge_divergence_max < 1e-10 ? 'pass' : 'warn');
  const energyGridOk = p.energy_integration_relative_difference < 0.05;
  setDiag('resultEnergyCheck', `${(p.energy_integration_relative_difference * 100).toFixed(2)}% difference`, energyGridOk ? 'pass' : 'warn');
  const weakOk = p.max_abs_metric_perturbation < 1e-3;
  setDiag('resultWeakField', `${weakOk ? 'PASS' : 'OUTSIDE SAFE RANGE'} · ${sci(p.max_abs_metric_perturbation)}`, weakOk ? 'pass' : 'warn');

  setText('engineScienceNote',
    `The solver includes an ideal homogeneous isotropic linear-elastic support medium (E = ${sci(data.parameters.support_young_modulus_pa)} Pa, ν = ${data.parameters.support_poisson_ratio}, ρ = ${data.parameters.support_mass_density_kg_m3} kg/m³). The periodic elastic model balances the static magnetic load with relative residual ${sci(d.support_equilibrium_residual_relative)}; combined spatial source conservation is ${sci(d.total_flat_background_source_conservation_relative)}. Important audit note: the full-source energy-condition flags are evaluated before the periodic metric solver removes each component's spatial mean. They do not certify the background-subtracted metric source as a standalone physical source. The support rest-density contrast is ${sci(d.support_rest_energy_contrast_to_peak_EM_energy_ratio)} times the peak EM energy density in this model, and dominates the computed support contribution to the weak-field ray deflection. This is a model-decomposition diagnostic, not a prediction for a finite apparatus. The model remains static, linearized and periodic; it does not solve a moving warp profile or FTL propagation.`
  );
  setText('engineRunStatus', `SOLVE COMPLETE · grid ${data.parameters.grid_size}³ · ${data.model.gravity_method}`);
  byId('engineRunStatus').className = 'engine-run-status success';
  byId('exportScienceBtn').disabled = false;

  if (typeof window.SpacetimeLabApplyScientificData === 'function') {
    window.SpacetimeLabApplyScientificData(data);
  } else {
    window.addEventListener('spacetime:scene-ready', () => window.SpacetimeLabApplyScientificData?.(data), { once: true });
  }
}

async function runScientificSolve() {
  const button = byId('runScienceBtn');
  const status = byId('engineRunStatus');
  button.disabled = true;
  button.innerHTML = '<span>…</span> SOLVING';
  status.className = 'engine-run-status';
  status.textContent = 'Running magnetic field, elastic support, source-balance, metric and ray calculations…';

  const payload = {
    peak_field_t: Number(byId('scienceB').value),
    sigma_m: Number(byId('scienceSigma').value),
    impact_ratio: Number(byId('scienceImpact').value),
    grid_size: Number(byId('scienceGrid').value),
    box_factor: 8.0,
    support_young_modulus_pa: Number(byId('supportYoung').value),
    support_poisson_ratio: Number(byId('supportNu').value),
    support_mass_density_kg_m3: Number(byId('supportDensity').value),
  };

  try {
    const response = await fetch('/api/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const body = await response.json();
    if (!response.ok) {
      const detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail || body);
      throw new Error(detail);
    }
    latestResult = body;
    showResult(body);
  } catch (error) {
    status.className = 'engine-run-status error';
    status.textContent = `ENGINE ERROR · ${error.message}. Start the app with run_engine.sh or the README instructions.`;
  } finally {
    button.disabled = false;
    button.innerHTML = '<span>▶</span> RUN SCIENTIFIC SOLVE';
  }
}

function exportResult() {
  if (!latestResult) return;
  const blob = new Blob([JSON.stringify(latestResult, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = 'spacetime-lab-scientific-result-v0.3.1.json';
  anchor.click();
  URL.revokeObjectURL(url);
}

byId('runScienceBtn')?.addEventListener('click', runScientificSolve);
byId('exportScienceBtn')?.addEventListener('click', exportResult);

// Check that the Python backend is connected before the first user run.
fetch('/api/health').then((response) => {
  if (!response.ok) throw new Error('backend unavailable');
  return response.json();
}).then((health) => {
  setText('engineRunStatus', `BACKEND ONLINE · ${health.engine_version} · ${health.scientific_scope}`);
}).catch(() => {
  setText('engineRunStatus', 'Backend not connected. Start the app using ./run_engine.sh or python -m uvicorn backend.main:app --reload --port 8000.');
});
