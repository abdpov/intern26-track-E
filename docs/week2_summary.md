# Week 2 Summary & Solver Convergence Notes — Task E2

## 1. Validated Solver Convergence Settings (`ngspice-47`)
For stiff current-threshold and Sun/Koch switching transitions in `.subckt mtj_behav` / `.subckt mtj_dyn` (and 1T-1MTJ bitcell simulations):
- `.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear`
- `.tran <tstep> <tstop> uic` (with `ic={state_init}` on `Cstate`)
- **Denominator guard:** `Bmtj p_int n I = V(p_int, n) / max(V(r_eff), {RP})` prevents initial-iteration division by zero under `uic`.
- **Method comparison (1T-1MTJ Write-1 + Write-0):**
  - `method=gear, reltol=1e-6`: `1749` points, `s(W1)=0.9997`, `s(W0)=0.0003` (recommended — stiffly stable, zero ringing).
  - `method=trap, reltol=1e-6`: `1608` points, `s(W1)=0.9997`, `s(W0)=0.0003`.
  - `method=gear, reltol=1e-3`: `1243` points, `s(W1)=0.9997`, `s(W0)=0.0003`.

## 2. Week 2 Deliverables & Verification
- **Dynamic MTJ Subcircuit (`models/mtj_behav.lib`):** `dyn=2` Sun/Koch overdrive switching delay + `Cmtj=2f` parallel capacitance, plus 3-pin `.subckt mtj_dyn p n state_out`.
- **Xschem Symbols & Schematics (`schematics/`):** `mtj_behav.sym`, `mtj_dyn.sym`, `tb_mtj_day10_param.sch`, `tb_1t1mtj_bitcell.sch`.
- **Validation Figures (`docs/figures/`):**
  - `day8_tau_sw_vs_current.png`, `day8_pulse_rejection_and_cmtj.png`
  - `day9_pw_vs_current_shmoo.png`, `day9_dynamic_coercivity.png`
  - `day10_xschem_param_devices.png`
  - `day11_1t1mtj_asymmetry.png`
  - `day12_1t1mtj_write_read_regions.png`, `day12_pulse_duration_margins.png`
  - `week2_tau_sw_validation.png`
