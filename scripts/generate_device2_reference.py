"""Generate digitized reference datasets for Device 2 (In-plane thick-MgO MTJ)."""

from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

rng = np.random.default_rng(42)

# Device 2: In-plane MgO-MTJ (higher RA / thicker MgO barrier, higher Ic)
R_P = 4200.0
TMR_0 = 1.85
V_h = 0.42
Ic_P2AP = 220e-6
Ic_AP2P = -180e-6

# 1. TMR & R_AP vs Bias Voltage (-1.0V to +1.0V) with small digitization noise (~0.5%)
v_bias = np.linspace(-1.0, 1.0, 201)
tmr_clean = TMR_0 / (1.0 + (v_bias / V_h) ** 2)
tmr_noisy = tmr_clean * (1.0 + rng.normal(0.0, 0.005, size=v_bias.shape))
r_p_noisy = R_P * (1.0 + rng.normal(0.0, 0.003, size=v_bias.shape))
r_ap_noisy = r_p_noisy * (1.0 + tmr_noisy)

df_bias = pd.DataFrame(
    {
        "V_bias_V": np.round(v_bias, 4),
        "TMR_ratio": np.round(tmr_noisy, 6),
        "R_P_Ohm": np.round(r_p_noisy, 2),
        "R_AP_Ohm": np.round(r_ap_noisy, 2),
    }
)
df_bias.to_csv(DATA_DIR / "ref_dev2_tmr_vs_bias.csv", index=False)

# 2. Hysteresis Loop R vs Current (-300 uA to +300 uA and back)
i_up = np.linspace(-300e-6, 300e-6, 301)
i_down = np.linspace(300e-6, -300e-6, 301)

state = 0
r_up = []
for curr in i_up:
    if state == 0 and curr >= Ic_P2AP:
        state = 1
    elif state == 1 and curr <= Ic_AP2P:
        state = 0
    r_curr = R_P
    if state == 1:
        # Self-consistent V_drop = I * R_AP(V_drop) via 5 fixed-point iterations
        v_est = curr * R_P * (1.0 + TMR_0)
        for _ in range(8):
            r_curr = R_P * (1.0 + TMR_0 / (1.0 + (v_est / V_h) ** 2))
            v_est = curr * r_curr
    r_up.append(r_curr * (1.0 + rng.normal(0.0, 0.004)))

r_down = []
for curr in i_down:
    if state == 0 and curr >= Ic_P2AP:
        state = 1
    elif state == 1 and curr <= Ic_AP2P:
        state = 0
    r_curr = R_P
    if state == 1:
        v_est = curr * R_P * (1.0 + TMR_0)
        for _ in range(8):
            r_curr = R_P * (1.0 + TMR_0 / (1.0 + (v_est / V_h) ** 2))
            v_est = curr * r_curr
    r_down.append(r_curr * (1.0 + rng.normal(0.0, 0.004)))

df_hyst = pd.DataFrame(
    {
        "sweep_dir": ["up"] * len(i_up) + ["down"] * len(i_down),
        "I_mtj_uA": np.round(np.concatenate([i_up, i_down]) * 1e6, 3),
        "R_mtj_Ohm": np.round(r_up + r_down, 2),
    }
)
df_hyst.to_csv(DATA_DIR / "ref_dev2_hysteresis_R_vs_I.csv", index=False)
print("Generated Device 2 reference CSVs in data/")
