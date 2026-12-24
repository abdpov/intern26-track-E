# Day 18: Behavioural Model Limitations & Divergence from Full LLG Physics

## 1. Quantitative Comparison: 3D Macrospin LLG-STT vs. `ngspice` (`dyn=2`)
At $I_{\text{write}} = 180\,\mu\text{A}$ ($1.8\times I_{c0}$ for `pmtj_base`, $\theta_0 = 0.05\,\text{rad}$, $\tau_0 = 0.5\,\text{ns}$):
- **Full 3D LLG-STT ($t_{50\%}$):** `1.972 ns`
- **Behavioural `ngspice` `dyn=2` ($t_{50\%}$):** `2.158 ns` (`+9.4%` discrepancy in midpoint delay)
- **Trajectory RMSE on $s(t)$:** `0.1838`
- **Figure:** [day18_llg_vs_behavioural_limitations.png](figures/day18_llg_vs_behavioural_limitations.png)

## 2. Regimes Where the Behavioural Model Diverges from Full LLG
1. **Precessional Incubation & Oscillatory Ringing:**
   - Full LLG exhibits GHz Larmor precession ($m_x, m_y$ oscillations) and an initial *incubation delay* when $\theta \approx \theta_0$ because STT torque $\propto \sin\theta$ is initially small, followed by rapid mid-transition switching.
   - Our 1st-order `Cstate` integrator (`dyn=2`) rises monotonically from $t=0$ without precessional oscillations, producing the `0.1838` trajectory RMSE despite matching $t_{50\%}$.
2. **Thermal Stochasticity ($T = 300\,\text{K}$) & Sub-Threshold Néel-Brown Activation:**
   - Real MTJs at finite temperature experience thermal field fluctuations ($\mathbf{H}_{\text{th}}$), causing stochastic switching-time distributions and finite sub-threshold switching probability ($\tau \propto \exp[\Delta(1 - I/I_{c0})]$).
   - Our deterministic `ngspice` model has a sharp cutoff at $I_{c0}$ and zero switching below $I_{c0}$ (handled separately via Monte Carlo parameter spread on Days 19–20).
3. **Dynamic Coercivity Lag vs. Quasi-Static Barrier:**
   - On fast triangular ramps (`t_half = 0.5 us`), finite $\tau_{\text{sw}}$ causes `Ic_app = 130.04 uA` (`+14.41%` above calibrated `113.66 uA`), converging toward `120.57 uA` (`+6.08%`) at `t_half = 10 us` due to the bistable restoring barrier $\tau_{\text{latch}}$.
4. **High-Bias Asymmetry & VCMA:**
   - Above $|V| > 1\,\text{V}$, real MgO MTJs show bias-polarity asymmetry in $\text{TMR}(V)$ and Voltage-Controlled Magnetic Anisotropy (VCMA) modulation of $I_c(V)$, which are approximated by a symmetric Lorentzian $\text{TMR}(V)$ and constant $I_{c0}$ in `mtj_behav.lib`.
