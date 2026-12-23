"""Day 16-17 Error Benchmarking: automated ngspice batch runs & goodness-of-fit metrics."""

from pathlib import Path
import subprocess
import tempfile
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
DATA_DIR = ROOT / "data"
FIG_DIR = ROOT / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)
NGSPICE_EXE = r"C:\msys64\ucrt64\bin\ngspice_con.exe"

DEVICES = [
    {
        "key": "dev1",
        "label": "Device 1 (p-MTJ)",
        "subckt": "mtj_pmtj_base",
        "bias_csv": DATA_DIR / "ref_tmr_vs_bias.csv",
        "hyst_csv": DATA_DIR / "ref_hysteresis_R_vs_I.csv",
        "i_max_uA": 150.0,
        "target_tmr0": 1.5,
        "target_vh": 0.5,
        "target_ic_p2ap": 100.0,
        "target_ic_ap2p": -80.0,
    },
    {
        "key": "dev2",
        "label": "Device 2 (in-plane MTJ)",
        "subckt": "mtj_ipmtj_thick",
        "bias_csv": DATA_DIR / "ref_dev2_tmr_vs_bias.csv",
        "hyst_csv": DATA_DIR / "ref_dev2_hysteresis_R_vs_I.csv",
        "i_max_uA": 300.0,
        "target_tmr0": 1.85,
        "target_vh": 0.42,
        "target_ic_p2ap": 220.0,
        "target_ic_ap2p": -180.0,
    },
]


def run_ngspice_dc(dev: dict) -> Path:
    """Run DC voltage sweep (-1V to +1V) for P and AP states."""
    out_path = DATA_DIR / f"sim_bench_{dev['key']}_dc.txt"
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".cir", dir=MODELS_DIR, delete=False
    ) as f:
        f.write(
            f"""* Automated DC benchmark for {dev['subckt']}
.include mtj_library.lib
Vbias v_src 0 DC 0
Vmeas_p v_src vp DC 0
Xp vp 0 {dev['subckt']} PARAMS: state_init=0 dyn=0
Vmeas_ap v_src vap DC 0
Xap vap 0 {dev['subckt']} PARAMS: state_init=1 dyn=0
.options reltol=1e-7 abstol=1e-12 vntol=1e-9
.dc Vbias -1.0 1.0 0.01
.control
run
set wr_vecnames
set wr_singlescale
wrdata ../data/{out_path.name} v(v_src) i(Vmeas_p) i(Vmeas_ap) v(Xp.Xcore.r_eff) v(Xap.Xcore.r_eff) v(Xap.Xcore.tmr)
quit
.endc
.end
"""
        )
        cir_path = Path(f.name)
    try:
        subprocess.run(
            [NGSPICE_EXE, "-b", cir_path.name],
            cwd=MODELS_DIR,
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
    finally:
        cir_path.unlink(missing_ok=True)
    return out_path


def run_ngspice_hyst(dev: dict) -> Path:
    """Run bidirectional triangular current ramp for R-I hysteresis."""
    out_path = DATA_DIR / f"sim_bench_{dev['key']}_hyst.txt"
    imax = dev["i_max_uA"]
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".cir", dir=MODELS_DIR, delete=False
    ) as f:
        f.write(
            f"""* Automated hysteresis benchmark for {dev['subckt']}
.include mtj_library.lib
Ibias 0 v_src PWL(0 -{imax}u 500n {imax}u 1000n -{imax}u)
Vmeas v_src vp DC 0
Xmtj vp 0 {dev['subckt']} PARAMS: state_init=0 dyn=2
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran 0.5n 1000n uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata ../data/{out_path.name} v(vp) i(Vmeas) v(Xmtj.Xcore.s) v(Xmtj.Xcore.r_eff)
quit
.endc
.end
"""
        )
        cir_path = Path(f.name)
    try:
        subprocess.run(
            [NGSPICE_EXE, "-b", cir_path.name],
            cwd=MODELS_DIR,
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
    finally:
        cir_path.unlink(missing_ok=True)
    return out_path


def benchmark_device(dev: dict) -> tuple[dict, dict]:
    """Run DC & hysteresis sims and compute MAE, RMSE, and relative errors."""
    dc_path = run_ngspice_dc(dev)
    hyst_path = run_ngspice_hyst(dev)

    df_dc = pd.read_csv(dc_path, sep=r"\s+")
    ref_b = pd.read_csv(dev["bias_csv"])

    v = df_dc["v(v_src)"].to_numpy()
    ip_sim = df_dc["i(Vmeas_p)"].to_numpy()
    iap_sim = df_dc["i(Vmeas_ap)"].to_numpy()
    rp_sim = df_dc["v(Xp.Xcore.r_eff)"].to_numpy()
    rap_sim = df_dc["v(Xap.Xcore.r_eff)"].to_numpy()
    tmr_sim = df_dc["v(Xap.Xcore.tmr)"].to_numpy()

    rp_ref = ref_b["R_P_Ohm"].to_numpy()
    rap_ref = ref_b["R_AP_Ohm"].to_numpy()
    tmr_ref = ref_b["TMR_ratio"].to_numpy()
    ip_ref = v / rp_ref
    iap_ref = v / rap_ref

    idx_0 = np.argmin(np.abs(v))
    tmr0_sim = float(tmr_sim[idx_0])
    # Extract simulated Vh where TMR(V) = TMR0 / 2
    pos_mask = v >= 0
    vh_sim = float(np.interp(tmr0_sim / 2.0, tmr_sim[pos_mask][::-1], v[pos_mask][::-1]))

    # Hysteresis metrics
    df_h = pd.read_csv(hyst_path, sep=r"\s+")
    ref_h = pd.read_csv(dev["hyst_csv"])
    i_uA = df_h["i(Vmeas)"].to_numpy() * 1e6
    s = df_h["v(Xmtj.Xcore.s)"].to_numpy()
    r_h = df_h["v(Xmtj.Xcore.r_eff)"].to_numpy()

    mid = np.argmax(i_uA)
    i_up_s, r_up_s = i_uA[: mid + 1], r_h[: mid + 1]
    i_dn_s, r_dn_s = i_uA[mid:], r_h[mid:]
    ord_up, ord_dn = np.argsort(i_up_s), np.argsort(i_dn_s)

    ref_up = ref_h[ref_h["sweep_dir"] == "up"]
    ref_dn = ref_h[ref_h["sweep_dir"] == "down"]
    r_up_i = np.interp(ref_up["I_mtj_uA"].to_numpy(), i_up_s[ord_up], r_up_s[ord_up])
    r_dn_i = np.interp(ref_dn["I_mtj_uA"].to_numpy(), i_dn_s[ord_dn], r_dn_s[ord_dn])
    err_ri = np.concatenate([r_up_i - ref_up["R_mtj_Ohm"].to_numpy(), r_dn_i - ref_dn["R_mtj_Ohm"].to_numpy()])

    idx_up = np.where(s[:mid] >= 0.5)[0]
    idx_dn = np.where(s[mid:] <= 0.5)[0]
    ic_p2ap_sim = float(i_uA[idx_up[0]]) if len(idx_up) else np.nan
    ic_ap2p_sim = float(i_uA[mid + idx_dn[0]]) if len(idx_dn) else np.nan

    metrics = {
        "device": dev["subckt"],
        "MAE_RP_Ohm": float(np.mean(np.abs(rp_sim - rp_ref))),
        "RMSE_RP_Ohm": float(np.sqrt(np.mean((rp_sim - rp_ref) ** 2))),
        "MAE_RAP_Ohm": float(np.mean(np.abs(rap_sim - rap_ref))),
        "RMSE_RAP_Ohm": float(np.sqrt(np.mean((rap_sim - rap_ref) ** 2))),
        "MAE_IP_uA": float(np.mean(np.abs(ip_sim - ip_ref)) * 1e6),
        "RMSE_IP_uA": float(np.sqrt(np.mean((ip_sim - ip_ref) ** 2)) * 1e6),
        "MAE_IAP_uA": float(np.mean(np.abs(iap_sim - iap_ref)) * 1e6),
        "RMSE_IAP_uA": float(np.sqrt(np.mean((iap_sim - iap_ref) ** 2)) * 1e6),
        "MAE_RI_Ohm": float(np.mean(np.abs(err_ri))),
        "RMSE_RI_Ohm": float(np.sqrt(np.mean(err_ri ** 2))),
        "TMR0_rel_err_pct": abs(tmr0_sim - dev["target_tmr0"]) / dev["target_tmr0"] * 100.0,
        "Vh_rel_err_pct": abs(vh_sim - dev["target_vh"]) / dev["target_vh"] * 100.0,
        "Ic_P2AP_rel_err_pct": abs(ic_p2ap_sim - dev["target_ic_p2ap"]) / abs(dev["target_ic_p2ap"]) * 100.0,
        "Ic_AP2P_rel_err_pct": abs(ic_ap2p_sim - dev["target_ic_ap2p"]) / abs(dev["target_ic_ap2p"]) * 100.0,
    }
    curves = {
        "v": v, "tmr_sim": tmr_sim, "tmr_ref": tmr_ref,
        "iap_sim": iap_sim, "iap_ref": iap_ref,
        "i_up_s": i_up_s, "r_up_s": r_up_s, "i_dn_s": i_dn_s, "r_dn_s": r_dn_s,
        "ref_up": ref_up, "ref_dn": ref_dn,
    }
    return metrics, curves


def main() -> None:
    all_metrics = []
    all_curves = {}
    for dev in DEVICES:
        m, c = benchmark_device(dev)
        all_metrics.append(m)
        all_curves[dev["key"]] = c

    df_m = pd.DataFrame(all_metrics)
    df_m.to_csv(DATA_DIR / "day17_error_benchmark.csv", index=False)
    print("=== Day 16-17 Quantitative Error Benchmark ===")
    print(df_m.T.to_string())

    # Plot 2x2 cross-device benchmark
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.0))
    for col, dev in enumerate(DEVICES):
        c = all_curves[dev["key"]]
        ax_top = axes[0, col]
        ax_top.plot(c["v"], c["tmr_sim"] * 100, linewidth=2.0, label="ngspice simulated")
        ax_top.plot(c["v"], c["tmr_ref"] * 100, "--", color="black", alpha=0.75, label="Literature CSV")
        ax_top.set_title(f"{dev['label']}: TMR vs. Bias")
        ax_top.set_xlabel("Bias Voltage $V_{bias}$ (V)")
        ax_top.set_ylabel("TMR (%)")
        ax_top.grid(True, alpha=0.3)
        ax_top.legend(fontsize=8.5)

        ax_bot = axes[1, col]
        ax_bot.plot(c["i_up_s"], c["r_up_s"] / 1e3, linewidth=2.0, label="ngspice P$\\rightarrow$AP")
        ax_bot.plot(c["i_dn_s"], c["r_dn_s"] / 1e3, linewidth=2.0, label="ngspice AP$\\rightarrow$P")
        ax_bot.plot(c["ref_up"]["I_mtj_uA"], c["ref_up"]["R_mtj_Ohm"] / 1e3, "--", color="black", alpha=0.7, label="Reference CSV")
        ax_bot.plot(c["ref_dn"]["I_mtj_uA"], c["ref_dn"]["R_mtj_Ohm"] / 1e3, "--", color="black", alpha=0.7)
        ax_bot.set_title(f"{dev['label']}: R–I Hysteresis")
        ax_bot.set_xlabel("Current $I_{MTJ}$ ($\\mu$A)")
        ax_bot.set_ylabel("Resistance ($\\mathrm{k}\\Omega$)")
        ax_bot.grid(True, alpha=0.3)
        ax_bot.legend(fontsize=8.0)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "day17_cross_device_benchmark.png", dpi=150)
    plt.close(fig)
    print(f"\nSaved benchmark CSV and figure to {FIG_DIR}")


if __name__ == "__main__":
    main()
