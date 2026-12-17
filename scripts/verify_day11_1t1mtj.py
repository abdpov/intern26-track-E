"""Day 11 verification script: 1T-1MTJ bitcell Write-1 vs Write-0 source-degeneration asymmetry."""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
SIM_FILE = ROOT / "data" / "sim_day11_1t1mtj.txt"
FIG_DIR = ROOT / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    df = pd.read_csv(SIM_FILE, sep=r"\s+")
    t_ns = df["time"].to_numpy() * 1e9
    v_bl = df["v(bl)"].to_numpy()
    v_wl = df["v(wl)"].to_numpy()
    v_sl = df["v(sl)"].to_numpy()
    v_mid = df["v(mid)"].to_numpy()
    i_uA = df["i(Vmeas)"].to_numpy() * 1e6
    s = df["v(state_out)"].to_numpy()
    r_eff = df["v(Xmtj.r_eff)"].to_numpy()

    # Effective V_GS of NMOS access transistor (source is whichever of mid, sl is lower)
    v_s_nmos = np.minimum(v_mid, v_sl)
    v_gs = v_wl - v_s_nmos

    # Sample Write-1 (t in 3..5 ns before switching completes) & Write-0 (t in 17..19 ns)
    w1_mask = (t_ns >= 2.2) & (t_ns <= 11.8)
    w0_mask = (t_ns >= 16.2) & (t_ns <= 25.8)

    w1_pre = (t_ns >= 2.2) & (t_ns <= 3.0)
    w0_pre = (t_ns >= 16.2) & (t_ns <= 17.5)

    i_w1_init = float(np.mean(i_uA[w1_pre]))
    vgs_w1 = float(np.mean(v_gs[w1_pre]))
    vmid_w1 = float(np.mean(v_mid[w1_pre]))

    i_w0_init = float(np.mean(i_uA[w0_pre]))
    vgs_w0 = float(np.mean(v_gs[w0_pre]))
    vmid_w0 = float(np.mean(v_mid[w0_pre]))

    idx_p2ap = np.where((t_ns >= 2.0) & (t_ns <= 12.0) & (s >= 0.5))[0]
    idx_ap2p = np.where((t_ns >= 16.0) & (t_ns <= 26.0) & (s <= 0.5))[0]
    t_sw_w1 = float(t_ns[idx_p2ap[0]] - 2.025) if len(idx_p2ap) else np.nan
    t_sw_w0 = float(t_ns[idx_ap2p[0]] - 16.025) if len(idx_ap2p) else np.nan

    print("=== Day 11: 1T-1MTJ Source-Degeneration Asymmetry ===")
    print(f"Write-1 (P -> AP, BL=1.0V, SL=0V, WL=1.2V):")
    print(f"  V_mid = {vmid_w1:.3f} V, V_GS = {vgs_w1:.3f} V, I_init = {i_w1_init:+.2f} uA, t_50% = {t_sw_w1:.3f} ns, s_after = {s[np.argmin(np.abs(t_ns-14.0))]:.4f}")
    print(f"Write-0 (AP -> P, BL=0V, SL=1.0V, WL=1.2V):")
    print(f"  V_mid = {vmid_w0:.3f} V, V_GS = {vgs_w0:.3f} V, I_init = {i_w0_init:+.2f} uA, t_50% = {t_sw_w0:.3f} ns, s_after = {s[-1]:.4f}")
    print(f"Source-degeneration V_GS drop (Write-0 vs Write-1): {vgs_w1 - vgs_w0:.3f} V")

    # Plot
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(8.5, 7.2), sharex=True)
    ax1.plot(t_ns, v_wl, label="$V_{WL}$", linewidth=1.6, linestyle="--")
    ax1.plot(t_ns, v_bl, label="$V_{BL}$", linewidth=1.6)
    ax1.plot(t_ns, v_sl, label="$V_{SL}$", linewidth=1.6)
    ax1.plot(t_ns, v_mid, label="$V_{mid}$ (source degen. in Write-0)", linewidth=1.8, color="tab:red")
    ax1.set_ylabel("Voltage (V)")
    ax1.set_title("Day 11: 1T-1MTJ Bitcell Write-1 vs. Write-0 Source-Degeneration Asymmetry")
    ax1.grid(True, alpha=0.3)
    ax1.legend(ncol=4, fontsize=8.5, loc="upper right")

    ax2_r = ax2.twinx()
    l1 = ax2.plot(t_ns, i_uA, color="tab:blue", linewidth=1.8, label="$I_{MTJ}$ ($\\mu$A)")
    l2 = ax2_r.plot(t_ns, v_gs, color="tab:green", linewidth=1.6, linestyle="-.", label="Effective $V_{GS}$ (V)")
    ax2.axhline(100, color="gray", linestyle=":", linewidth=0.9)
    ax2.axhline(-80, color="gray", linestyle=":", linewidth=0.9)
    ax2.set_ylabel("$I_{MTJ}$ ($\\mu$A)", color="tab:blue")
    ax2_r.set_ylabel("$V_{GS}$ (V)", color="tab:green")
    ax2.grid(True, alpha=0.3)
    lines = l1 + l2
    ax2.legend(lines, [l.get_label() for l in lines], loc="upper right", fontsize=8.5)

    ax3_r = ax3.twinx()
    l3 = ax3.plot(t_ns, s, color="tab:purple", linewidth=2.0, label="State `state_out`")
    l4 = ax3_r.plot(t_ns, r_eff / 1e3, color="tab:orange", linewidth=1.6, linestyle="--", label="$R_{MTJ}$ ($\\mathrm{k}\\Omega$)")
    ax3.set_ylabel("State $s$", color="tab:purple")
    ax3.set_ylim(-0.08, 1.08)
    ax3_r.set_ylabel("$R_{MTJ}$ ($\\mathrm{k}\\Omega$)", color="tab:orange")
    ax3.set_xlabel("Time (ns)")
    ax3.grid(True, alpha=0.3)
    lines3 = l3 + l4
    ax3.legend(lines3, [l.get_label() for l in lines3], loc="upper right", fontsize=8.5)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "day11_1t1mtj_asymmetry.png", dpi=150)
    plt.close(fig)
    print(f"Saved Day 11 figure to {FIG_DIR}")


if __name__ == "__main__":
    main()
