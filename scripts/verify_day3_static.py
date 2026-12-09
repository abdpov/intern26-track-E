"""Day 3 verification script: static MTJ I-V and bias-dependent TMR(V) vs reference."""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
SIM_FILE = ROOT / "data" / "sim_static_dc.txt"
REF_FILE = ROOT / "data" / "ref_tmr_vs_bias.csv"
FIG_DIR = ROOT / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    sim = pd.read_csv(SIM_FILE, sep=r"\s+")
    ref = pd.read_csv(REF_FILE)

    v_bias = sim["v(v_src)"].to_numpy()
    i_p = sim["i(Vmeas_p)"].to_numpy()
    i_ap = sim["i(Vmeas_ap)"].to_numpy()
    r_p_sim = sim["v(Xmtj_p.r_eff)"].to_numpy()
    r_ap_sim = sim["v(Xmtj_ap.r_eff)"].to_numpy()
    tmr_sim = sim["v(Xmtj_ap.tmr)"].to_numpy()

    # Also compute resistance directly from V / I for non-zero bias points
    nz = np.abs(v_bias) > 1e-9
    r_p_vi = np.where(nz, v_bias / np.where(nz, i_p, 1.0), r_p_sim)
    r_ap_vi = np.where(nz, v_bias / np.where(nz, i_ap, 1.0), r_ap_sim)
    tmr_vi = (r_ap_vi - r_p_vi) / r_p_vi

    r_p_ref = ref["R_P_Ohm"].to_numpy()
    r_ap_ref = ref["R_AP_Ohm"].to_numpy()
    tmr_ref = ref["TMR_ratio"].to_numpy()

    mae_rp = np.mean(np.abs(r_p_vi - r_p_ref))
    mae_rap = np.mean(np.abs(r_ap_vi - r_ap_ref))
    rmse_rap = np.sqrt(np.mean((r_ap_vi - r_ap_ref) ** 2))
    mae_tmr = np.mean(np.abs(tmr_vi - tmr_ref))
    rmse_tmr = np.sqrt(np.mean((tmr_vi - tmr_ref) ** 2))

    idx_zero = np.argmin(np.abs(v_bias))
    idx_vh = np.argmin(np.abs(v_bias - 0.5))

    print("=== Day 3 Static MTJ Verification ===")
    print(f"Points simulated: {len(v_bias)} (V = {v_bias[0]:.2f} V to {v_bias[-1]:.2f} V)")
    print(f"R_P  at V=0.0 V : {r_p_sim[idx_zero]:.2f} Ohm (target: 2500.00 Ohm)")
    print(f"R_AP at V=0.0 V : {r_ap_sim[idx_zero]:.2f} Ohm (target: 6250.00 Ohm)")
    print(f"TMR0 at V=0.0 V : {tmr_sim[idx_zero]*100:.2f}% (target: 150.00%)")
    print(f"TMR  at V=0.5 V : {tmr_vi[idx_vh]*100:.2f}% (target: 75.00% = TMR0/2)")
    print(f"MAE(R_P)        : {mae_rp:.6f} Ohm")
    print(f"MAE(R_AP)       : {mae_rap:.6f} Ohm | RMSE(R_AP): {rmse_rap:.6f} Ohm")
    print(f"MAE(TMR)        : {mae_tmr:.6f}     | RMSE(TMR) : {rmse_tmr:.6f}")

    # Plot 1: Static I-V curves (P vs AP)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(v_bias, i_p * 1e6, label="P state (linear, $R_P = 2.5\\,\\mathrm{k}\\Omega$)", linewidth=2)
    ax.plot(v_bias, i_ap * 1e6, label="AP state (nonlinear, $R_{AP}(V)$)", linewidth=2)
    ax.axhline(0, color="gray", linewidth=0.6, linestyle="--")
    ax.axvline(0, color="gray", linewidth=0.6, linestyle="--")
    ax.set_xlabel("Bias Voltage $V_{bias}$ (V)")
    ax.set_ylabel("MTJ Current $I_{MTJ}$ ($\\mu$A)")
    ax.set_title("Day 3: Static MTJ I-V Characteristics (ngspice)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG_DIR / "day3_static_iv.png", dpi=150)
    plt.close(fig)

    # Plot 2: TMR(V) and R_AP(V) vs reference
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    ax1.plot(v_bias, tmr_vi * 100, label="ngspice simulated", linewidth=2)
    ax1.plot(ref["V_bias_V"], tmr_ref * 100, "--", label="Reference CSV", linewidth=1.8)
    ax1.axvline(0.5, color="gray", linestyle=":", linewidth=1, label="$V_h = 0.5$ V")
    ax1.axvline(-0.5, color="gray", linestyle=":", linewidth=1)
    ax1.set_xlabel("Bias Voltage $V_{bias}$ (V)")
    ax1.set_ylabel("TMR (%)")
    ax1.set_title("TMR(V) Bias Roll-Off")
    ax1.grid(True, alpha=0.3)
    ax1.legend()

    ax2.plot(v_bias, r_ap_vi / 1e3, label="ngspice $R_{AP}(V)$", linewidth=2)
    ax2.plot(ref["V_bias_V"], r_ap_ref / 1e3, "--", label="Reference $R_{AP}(V)$", linewidth=1.8)
    ax2.plot(v_bias, r_p_vi / 1e3, ":", label="ngspice $R_P$", linewidth=1.8)
    ax2.set_xlabel("Bias Voltage $V_{bias}$ (V)")
    ax2.set_ylabel("Resistance ($\\mathrm{k}\\Omega$)")
    ax2.set_title("Effective Resistance vs. Bias")
    ax2.grid(True, alpha=0.3)
    ax2.legend()

    fig.tight_layout()
    fig.savefig(FIG_DIR / "day3_tmr_and_rap_vs_bias.png", dpi=150)
    plt.close(fig)
    print(f"Saved figures to {FIG_DIR}")


if __name__ == "__main__":
    main()
