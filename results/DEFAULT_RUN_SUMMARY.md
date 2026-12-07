# Default engine run — v0.3.1

Configuration: `B0=1 T`, `sigma=0.25 m`, `b/sigma=0.8`, grid `40^3`, periodic box `8 sigma`, `E=200 GPa`, `nu=0.30`, `rho=7800 kg/m^3`.

| Quantity | Value |
|---|---:|
| Grid-sampled peak magnetic field | `1.000034 T` |
| Maximum magnetic energy density | `3.97915e5 J/m^3` |
| Integrated magnetic energy | `9.41021e4 J` |
| Analytic infinite-domain magnetic energy | `9.41021e4 J` |
| Energy integration relative difference | `2.42330e-7` |
| Maximum current density | `1.05040e7 A/m^2` |
| Maximum Lorentz force density | `5.97677e6 N/m^3` |
| Maximum support displacement | `3.00387e-7 m` |
| Maximum support strain | `2.25054e-6` |
| Maximum support Cauchy stress norm | `9.29602e5 Pa` |
| Elastic equilibrium relative residual | `1.43180e-15` |
| `J x B` / Maxwell-stress-divergence mismatch | `7.93150e-4` |
| Combined flat-background spatial source-conservation residual | `1.71896e-15` |
| Maximum linearized metric perturbation | `2.55128e-30` |
| Relative numerical `div(B)` error | `3.27505e-15` |
| Total first-order ray deflection | `4.98542e-30 rad` |
| EM-source component deflection diagnostic | `6.67071e-39 rad` |
| Support-source component deflection diagnostic | `4.98542e-30 rad` |
| Support rest-density contrast / peak EM energy density | `4.74379e9` |

## Interpretation and audit notes

- The static magnetic field is divergence-free to numerical precision and its integrated energy agrees closely with the analytic profile integral.
- The periodic linear-elastic solver balances the centered static load to a very small residual in its idealized periodic cell.
- The combined spatial stress divergence is correspondingly small in the flat-background static approximation.
- The total first-order optical response is dominated by the modelled support medium's rest-density redistribution, not the electromagnetic stress-energy alone. The EM-only/support-only values are linear source-component diagnostics; neither component alone is a separately conserved physical source in this model.
- The full-source WEC/NEC/DEC/SEC flags are evaluated before the periodic solver removes the mean of each tensor component. They do not certify the background-subtracted metric source as an independent physical stress-energy tensor.
- The metric and optical outputs are static, linearized, periodic and background-subtracted. They are not predictions for an isolated apparatus.
- No dynamic metric pulse, moving warp wall, superluminal propagation, or FTL information transfer is calculated.

See `validation/SCIENTIFIC_VALIDATION_REPORT_v0.3.1.md` and the CSV/JSON sweep results for the independent numerical audit.
