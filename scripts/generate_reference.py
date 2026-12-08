import numpy as np
import pandas as pd

# Reference parameters
R_P = 2500.0       # Ohm
TMR_0 = 1.5        # 150%
V_h = 0.5          # V
Ic_P2AP = 100e-6   # A (+100 uA)
Ic_AP2P = -80e-6   # A (-80 uA)

# 1. TMR & R_AP vs Bias Voltage (-1.0V to +1.0V)
v_bias = np.linspace(-1.0, 1.0, 201)
tmr_v = TMR_0 / (1.0 + (v_bias / V_h) ** 2)
r_ap_v = R_P * (1.0 + tmr_v)
r_p_v = np.full_like(v_bias, R_P)

df_bias = pd.DataFrame({
    "V_bias_V": np.round(v_bias, 4),
    "TMR_ratio": np.round(tmr_v, 6),
    "R_P_Ohm": r_p_v,
    "R_AP_Ohm": np.round(r_ap_v, 2)
})
df_bias.to_csv("data/ref_tmr_vs_bias.csv", index=False)

# 2. Hysteresis Loop R vs Current (-150 uA to +150 uA and back)
i_up = np.linspace(-150e-6, 150e-6, 301)
i_down = np.linspace(150e-6, -150e-6, 301)

state = 0  # 0 = P, 1 = AP
r_up = []
for curr in i_up:
    if state == 0 and curr >= Ic_P2AP:
        state = 1
    elif state == 1 and curr <= Ic_AP2P:
        state = 0
    v_drop = curr * (R_P if state == 0 else R_P * (1 + TMR_0))
    tmr_eff = TMR_0 / (1.0 + (v_drop / V_h) ** 2)
    r_up.append(R_P if state == 0 else R_P * (1.0 + tmr_eff))

r_down = []
for curr in i_down:
    if state == 0 and curr >= Ic_P2AP:
        state = 1
    elif state == 1 and curr <= Ic_AP2P:
        state = 0
    v_drop = curr * (R_P if state == 0 else R_P * (1 + TMR_0))
    tmr_eff = TMR_0 / (1.0 + (v_drop / V_h) ** 2)
    r_down.append(R_P if state == 0 else R_P * (1.0 + tmr_eff))

df_hyst = pd.DataFrame({
    "sweep_dir": ["up"] * len(i_up) + ["down"] * len(i_down),
    "I_mtj_uA": np.round(np.concatenate([i_up, i_down]) * 1e6, 3),
    "R_mtj_Ohm": np.round(r_up + r_down, 2)
})
df_hyst.to_csv("data/ref_hysteresis_R_vs_I.csv", index=False)

print("Reference datasets generated successfully in data/")
