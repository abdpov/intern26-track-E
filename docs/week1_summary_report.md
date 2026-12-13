# Week 1 Summary Report — Task E2: ngspice Behavioural MTJ Model

## 1. Baseline Literature Parameters
| Parameter | Symbol | Target Value | Source / Role |
|---|---|---|---|
| Parallel resistance | $R_P$ | `2500.0 Ohm` | `docs/parameters.md` |
| Zero-bias anti-parallel resistance | $R_{AP0}$ | `6250.0 Ohm` | $R_P \cdot (1 + \text{TMR}_0)$ |
| Zero-bias TMR ratio | $\text{TMR}_0$ | `1.5` (`150%`) | `docs/parameters.md` |
| Half-maximum TMR bias voltage | $V_h$ | `0.5 V` | Bias roll-off scale |
| Critical switching current (P $\to$ AP) | $I_{c,P\to AP}$ | `+100.0 uA` | Threshold for $0 \to 1$ |
| Critical switching current (AP $\to$ P) | $I_{c,AP\to P}$ | `-80.0 uA` | Threshold for $1 \to 0$ |

## 2. Subcircuit Formulation (`.subckt mtj_behav p n`)
Implemented in `models/mtj_behav.lib` using smooth `B`-elements:
- **Bias-dependent TMR roll-off:**
  $$\text{TMR}(V) = \frac{\text{TMR}_0}{1 + (V / V_h)^2}$$
- **Effective resistance:**
  $$R_{\text{eff}}(V, s) = R_P \cdot \left(1 + \text{clip}(s, 0, 1) \cdot \text{TMR}(V)\right)$$
- **Bistable state-latching dynamics (`dyn=1`):**
  $$\tau_{\text{sw}} \frac{ds}{dt} = \text{set}(I)\,(1 - s) - \text{rst}(I)\,s + s(1 - s)(2s - 1)$$
  where $\text{set}(I)$ and $\text{rst}(I)$ are $C^\infty$ $\tanh$ threshold triggers centered at $I_{c,P\to AP}$ and $I_{c,AP\to P}$ ($\tau_{\text{sw}} = 0.5\text{ ns}$, $k_i = 40$).
- **Device I–V:**
  $$I_{\text{MTJ}} = \frac{V(p_{\text{int}}, n)}{\max(R_{\text{eff}}, R_P)}$$

## 3. Simulated vs. Target Metric Discrepancies

### 3.1 Static DC & Bias-Dependent TMR (`-1.0 V` to `+1.0 V`)
| Metric | Simulated (`ngspice-47`) | Target / Reference | Discrepancy |
|---|---|---|---|
| $R_P$ at $V = 0\text{ V}$ | `2500.00 Ohm` | `2500.00 Ohm` | `MAE = 0.000000 Ohm` |
| $R_{AP}$ at $V = 0\text{ V}$ | `6250.00 Ohm` | `6250.00 Ohm` | `MAE = 0.002274 Ohm`, `RMSE = 0.002731 Ohm` |
| $\text{TMR}_0$ at $V = 0\text{ V}$ | `150.0000%` | `150.0000%` | `MAE = 0.000000` |
| $\text{TMR}$ at $V = V_h = 0.5\text{ V}$ | `75.0000%` | `75.0000%` | `0.0000%` |

### 3.2 Current-Threshold Hysteresis & Read/Write Transient
| Metric | Simulated (`ngspice-47`) | Target / Reference | Notes / Discrepancy |
|---|---|---|---|
| $I_{c,P\to AP}$ (current ramp) | `+99.13 uA` | `+100.00 uA` | `-0.87%` (smooth `tanh` + finite $\tau_{\text{sw}}$) |
| $I_{c,AP\to P}$ (current ramp) | `-79.44 uA` | `-80.00 uA` | `-0.70%` (smooth `tanh` + finite $\tau_{\text{sw}}$) |
| $R(I)$ hysteresis loop vs. CSV | `MAE = 176.58 Ohm` (`169.90 Ohm` steady) | `ref_hysteresis_R_vs_I.csv` | `ngspice` solves self-consistent $V = I \cdot R_{AP}(V)$, whereas `generate_reference.py` approximated $V_{\text{drop}} \approx I \cdot R_{AP0}$ |
| Minimum write pulse width | `2.0 ns` ($s > 0.9997$) | $> \tau_{\text{sw}}$ | `5/5` `.tran` widths (`1n`–`50n`) converged |
| Read 0 / Read 2 (P, `+20 uA`) | `50.00 mV`, `2500.00 Ohm` | `50.00 mV`, `2500.00 Ohm` | Read disturbance $|\Delta s| \le 1.2\times 10^{-27}$ |
| Read 1 (AP, `+20 uA`) | `120.86 mV`, `6042.99 Ohm` | AP state, no disturb | Read margin `70.86 mV` (`2.42x`), $|\Delta s| = 0$ |

## 4. Summary Figures
- [summary_tmr_vs_bias.png](figures/summary_tmr_vs_bias.png)
- [summary_hysteresis_iv_ri.png](figures/summary_hysteresis_iv_ri.png)
- [summary_read_write_transient.png](figures/summary_read_write_transient.png)
