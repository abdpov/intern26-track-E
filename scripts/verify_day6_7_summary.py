"""Day 6-7 verification & summary script: curve-fitting errors (MAE/RMSE) & final plots."""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
FIG_DIR = ROOT / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)


def evaluate_static_tmr() -> dict:
    """Compare simulated DC TMR(V) and R_AP(V) against reference CSV."""
    sim = pd.read_csv(DATA_DIR / "sim_static_dc.txt", sep=r"\s+")
    ref = pd.read_csv(DATA_DIR / "ref_tmr_vs_bias.csv")

    v = sim["v(v_src)"].to_numpy()
    i_p = sim["i(Vmeas_p)"].to_numpy()
    i_ap = sim["i(Vmeas_ap)"].to_numpy()
    r_p = sim["v(Xmtj_p.r_eff)"].to_numpy()
    r_ap = sim["v(Xmtj_ap.r_eff)"].to_numpy()
    tmr = sim["v(Xmtj_ap.tmr)"].to_numpy()

    nz = np.abs(v) > 1e-9
    r_p_vi = np.where(nz, v / np.where(nz, i_p, 1.0), r_p)
    r_ap_vi = np.where(nz, v / np.where(nz, i_ap, 1.0), r_ap)
    tmr_vi = (r_ap_vi - r_p_vi) / r_p_vi

    r_p_ref = ref["R_P_Ohm"].to_numpy()
    r_ap_ref = ref["R_AP_Ohm"].to_numpy()
    tmr_ref = ref["TMR_ratio"].to_numpy()

    idx_0 = np.argmin(np.abs(v))
    idx_vh = np.argmin(np.abs(v - 0.5))

    # Plot 1: Summary TMR vs Bias and R_P/R_AP vs Bias
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))
    ax1.plot(v, tmr_vi * 100, label="ngspice simulated", linewidth=2.2)
    ax1.plot(ref["V_bias_V"], tmr_ref * 100, "--", color="black", label="Literature reference", linewidth=1.6)
    ax1.axvline(0.5, color="gray", linestyle=":", linewidth=1, label="$V_h = \\pm 0.5\\,\\mathrm{V}$")
    ax1.axvline(-0.5, color="gray", linestyle=":", linewidth=1)
    ax1.set_xlabel("Bias Voltage $V_{bias}$ (V)")
    ax1.set_ylabel("TMR (%)")
    ax1.set_title("TMR vs. Bias Voltage")
    ax1.grid(True, alpha=0.3)
    ax1.legend()

    ax2.plot(v, r_ap_vi / 1e3, label="ngspice $R_{AP}(V)$", linewidth=2.2)
    ax2.plot(ref["V_bias_V"], r_ap_ref / 1e3, "--", color="black", label="Reference $R_{AP}(V)$", linewidth=1.6)
    ax2.plot(v, r_p_vi / 1e3, label="ngspice $R_P$ ($2.5\\,\\mathrm{k}\\Omega$)", linewidth=2.0)
    ax2.set_xlabel("Bias Voltage $V_{bias}$ (V)")
    ax2.set_ylabel("Resistance ($\\mathrm{k}\\Omega$)")
    ax2.set_title("Static Resistance vs. Bias Voltage")
    ax2.grid(True, alpha=0.3)
    ax2.legend()

    fig.tight_layout()
    fig.savefig(FIG_DIR / "summary_tmr_vs_bias.png", dpi=150)
    plt.close(fig)

    return {
        "RP_0V": float(r_p[idx_0]),
        "RAP_0V": float(r_ap[idx_0]),
        "TMR0_pct": float(tmr[idx_0] * 100.0),
        "TMR_Vh_pct": float(tmr_vi[idx_vh] * 100.0),
        "MAE_RP_Ohm": float(np.mean(np.abs(r_p_vi - r_p_ref))),
        "MAE_RAP_Ohm": float(np.mean(np.abs(r_ap_vi - r_ap_ref))),
        "RMSE_RAP_Ohm": float(np.sqrt(np.mean((r_ap_vi - r_ap_ref) ** 2))),
        "MAE_TMR": float(np.mean(np.abs(tmr_vi - tmr_ref))),
        "RMSE_TMR": float(np.sqrt(np.mean((tmr_vi - tmr_ref) ** 2))),
    }


def evaluate_hysteresis() -> dict:
    """Compare simulated R-I hysteresis loop against digitized reference CSV."""
    sim = pd.read_csv(DATA_DIR / "sim_hysteresis_tran.txt", sep=r"\s+")
    ref = pd.read_csv(DATA_DIR / "ref_hysteresis_R_vs_I.csv")

    i_uA = sim["i(Vmeas)"].to_numpy() * 1e6
    v_mtj = sim["v(vp)"].to_numpy()
    s = sim["v(Xmtj.s)"].to_numpy()
    r_eff = sim["v(Xmtj.r_eff)"].to_numpy()

    mid = np.argmax(i_uA)
    i_up_sim, r_up_sim = i_uA[: mid + 1], r_eff[: mid + 1]
    i_dn_sim, r_dn_sim = i_uA[mid:], r_eff[mid:]

    # Sort for np.interp
    order_up = np.argsort(i_up_sim)
    order_dn = np.argsort(i_dn_sim)

    ref_up = ref[ref["sweep_dir"] == "up"]
    ref_dn = ref[ref["sweep_dir"] == "down"]

    r_up_interp = np.interp(ref_up["I_mtj_uA"].to_numpy(), i_up_sim[order_up], r_up_sim[order_up])
    r_dn_interp = np.interp(ref_dn["I_mtj_uA"].to_numpy(), i_dn_sim[order_dn], r_dn_sim[order_dn])

    err_up = r_up_interp - ref_up["R_mtj_Ohm"].to_numpy()
    err_dn = r_dn_interp - ref_dn["R_mtj_Ohm"].to_numpy()
    err_all = np.concatenate([err_up, err_dn])

    # Also compute error excluding +/- 3 uA around switching thresholds (finite transition width)
    mask_up = np.abs(ref_up["I_mtj_uA"].to_numpy() - 100.0) > 3.0
    mask_dn = np.abs(ref_dn["I_mtj_uA"].to_numpy() - (-80.0)) > 3.0
    err_steady = np.concatenate([err_up[mask_up], err_dn[mask_dn]])

    idx_up = np.where(s[:mid] >= 0.5)[0]
    idx_dn = np.where(s[mid:] <= 0.5)[0]
    ic_p2ap = float(i_uA[idx_up[0]])
    ic_ap2p = float(i_uA[mid + idx_dn[0]])

    # Plot 2: Summary Hysteresis (R-I and I-V)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5))
    ax1.plot(i_up_sim, r_up_sim / 1e3, label="ngspice P $\\rightarrow$ AP", linewidth=2.2)
    ax1.plot(i_dn_sim, r_dn_sim / 1e3, label="ngspice AP $\\rightarrow$ P", linewidth=2.2)
    ax1.plot(ref_up["I_mtj_uA"], ref_up["R_mtj_Ohm"] / 1e3, "--", color="black", alpha=0.75, label="Reference CSV")
    ax1.plot(ref_dn["I_mtj_uA"], ref_dn["R_mtj_Ohm"] / 1e3, "--", color="black", alpha=0.75)
    ax1.set_xlabel("MTJ Current $I_{MTJ}$ ($\\mu$A)")
    ax1.set_ylabel("Resistance $R_{MTJ}$ ($\\mathrm{k}\\Omega$)")
    ax1.set_title("Hysteretic R vs. I Loop (ngspice vs. Reference)")
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=8.5)

    ax2.plot(v_mtj[: mid + 1], i_up_sim, label="ngspice P $\\rightarrow$ AP", linewidth=2.2)
    ax2.plot(v_mtj[mid:], i_dn_sim, label="ngspice AP $\\rightarrow$ P", linewidth=2.2)
    ax2.axhline(100, color="tab:red", linestyle=":", linewidth=1.1, label="$I_{c,P\\rightarrow AP}=+100\\,\\mu$A")
    ax2.axhline(-80, color="tab:green", linestyle=":", linewidth=1.1, label="$I_{c,AP\\rightarrow P}=-80\\,\\mu$A")
    ax2.set_xlabel("MTJ Voltage $V_{MTJ}$ (V)")
    ax2.set_ylabel("MTJ Current $I_{MTJ}$ ($\\mu$A)")
    ax2.set_title("Hysteretic I-V Switching Characteristics")
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=8.5)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "summary_hysteresis_iv_ri.png", dpi=150)
    plt.close(fig)

    return {
        "Ic_P2AP_uA": ic_p2ap,
        "Ic_AP2P_uA": ic_ap2p,
        "MAE_R_all_Ohm": float(np.mean(np.abs(err_all))),
        "RMSE_R_all_Ohm": float(np.sqrt(np.mean(err_all ** 2))),
        "MAE_R_steady_Ohm": float(np.mean(np.abs(err_steady))),
        "RMSE_R_steady_Ohm": float(np.sqrt(np.mean(err_steady ** 2))),
    }


def evaluate_read_write() -> dict:
    """Analyze Read/Write transient waveforms and verify zero read disturbance."""
    sim = pd.read_csv(DATA_DIR / "sim_read_write.txt", sep=r"\s+")
    t_ns = sim["time"].to_numpy() * 1e9
    v_mtj = sim["v(vp)"].to_numpy()
    i_uA = sim["i(Vmeas)"].to_numpy() * 1e6
    s = sim["v(Xmtj.s)"].to_numpy()
    r_eff = sim["v(Xmtj.r_eff)"].to_numpy()

    def sample_window(t_start: float, t_end: float) -> tuple[float, float, float, float]:
        mask = (t_ns >= t_start) & (t_ns <= t_end)
        return (
            float(np.mean(v_mtj[mask]) * 1e3),
            float(np.mean(r_eff[mask])),
            float(np.max(np.abs(s[mask] - s[mask][0]))),
            float(np.mean(s[mask])),
        )

    v_r0, r_r0, ds_r0, s_r0 = sample_window(12.0, 18.0)
    v_r1, r_r1, ds_r1, s_r1 = sample_window(52.0, 58.0)
    v_r2, r_r2, ds_r2, s_r2 = sample_window(92.0, 98.0)

    # Plot 3: Read/Write transient waveforms
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(8.5, 6.8), sharex=True)
    ax1.plot(t_ns, i_uA, color="tab:blue", linewidth=1.8)
    ax1.axhline(100, color="tab:red", linestyle=":", linewidth=1, label="$+I_{c,P\\rightarrow AP}$ (+100 $\\mu$A)")
    ax1.axhline(-80, color="tab:green", linestyle=":", linewidth=1, label="$-I_{c,AP\\rightarrow P}$ (-80 $\\mu$A)")
    ax1.set_ylabel("$I_{MTJ}$ ($\\mu$A)")
    ax1.set_title("Day 6-7: Read / Write Transient Waveforms (Zero Read Disturbance)")
    ax1.legend(loc="upper right", fontsize=8.5)
    ax1.grid(True, alpha=0.3)

    ax2.plot(t_ns, v_mtj * 1e3, color="tab:purple", linewidth=1.8)
    ax2.set_ylabel("$V_{MTJ}$ (mV)")
    ax2.grid(True, alpha=0.3)

    ax3.plot(t_ns, r_eff / 1e3, color="tab:orange", linewidth=1.8, label="$R_{MTJ}$ ($\\mathrm{k}\\Omega$)")
    ax3.set_ylabel("$R_{MTJ}$ ($\\mathrm{k}\\Omega$)")
    ax3.set_xlabel("Time (ns)")
    ax3.grid(True, alpha=0.3)

    # Annotate Read/Write windows
    for x, lbl in [(15, "Read P"), (35, "Write AP"), (55, "Read AP"), (75, "Write P"), (95, "Read P")]:
        ax1.text(x, 145, lbl, ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.set_ylim(-135, 175)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "summary_read_write_transient.png", dpi=150)
    plt.close(fig)

    return {
        "Read0_V_mV": v_r0,
        "Read0_R_Ohm": r_r0,
        "Read0_ds": ds_r0,
        "Read1_V_mV": v_r1,
        "Read1_R_Ohm": r_r1,
        "Read1_ds": ds_r1,
        "Read2_V_mV": v_r2,
        "Read2_R_Ohm": r_r2,
        "Read2_ds": ds_r2,
        "Read_Margin_mV": v_r1 - v_r0,
    }


def main() -> None:
    m_static = evaluate_static_tmr()
    m_hyst = evaluate_hysteresis()
    m_rw = evaluate_read_write()

    print("=== Day 6-7 Quantitative Summary ===")
    print("[1] Static TMR(V) & R_AP(V) vs Reference:")
    for k, v in m_static.items():
        print(f"    {k:16s}: {v:.6f}")
    print("[2] Hysteresis R(I) vs Reference:")
    for k, v in m_hyst.items():
        print(f"    {k:16s}: {v:.4f}")
    print("[3] Read/Write Transient Verification:")
    for k, v in m_rw.items():
        print(f"    {k:16s}: {v:.6g}")
    print(f"Saved summary figures to {FIG_DIR}")


if __name__ == "__main__":
    main()
