"""Day 19 verification: Sense-amplifier read margin & Gaussian process-variation corners."""

from pathlib import Path
import subprocess
import tempfile
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
SIM_FILE = ROOT / "data" / "sim_day19_sense_amp.txt"
FIG_DIR = ROOT / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)
NGSPICE_EXE = r"C:\msys64\ucrt64\bin\ngspice_con.exe"


def sample_gaussian_mtj(n: int = 100, seed: int = 42) -> pd.DataFrame:
    """Generate Gaussian process-variation samples (sigma_RP=7%, sigma_TMR0=5%, sigma_Ic=8%)."""
    rng = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "RP": np.clip(rng.normal(2500.0, 2500.0 * 0.07, n), 1500.0, 4000.0),
            "TMR0": np.clip(rng.normal(1.5, 1.5 * 0.05, n), 0.8, 2.5),
            "Ic_p2ap_uA": np.clip(rng.normal(100.0, 100.0 * 0.08, n), 60.0, 150.0),
            "Ic_ap2p_uA": np.clip(rng.normal(-80.0, 80.0 * 0.08, n), -130.0, -45.0),
        }
    )


def run_sense_corner(rp: float, tmr0: float, ic_p2ap: float, ic_ap2p: float) -> tuple[float, float, float]:
    """Run sense-amp read testbench for one parameter corner; return (I_P, I_AP, I_ref) in uA."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".cir", dir=MODELS_DIR, delete=False
    ) as f:
        out_txt = Path(f.name).with_suffix(".txt")
        f.write(
            f"""* Day 19 corner: RP={rp}, TMR0={tmr0}
.include mtj_behav.lib
.include nmos_access.lib
Vbl bl_src 0 PWL(0 0 1n 0 1.05n 0.20 11n 0.20 11.05n 0 12n 0)
Vwl wl 0 PWL(0 0 1n 0 1.05n 1.20 11n 1.20 11.05n 0 12n 0)
Vmeas_p bl_src bl_p DC 0
Xmtj_p bl_p mid_p s_p mtj_dyn PARAMS: RP={rp:.2f} TMR0={tmr0:.4f} Vh=0.5 state_init=0 Ic_p2ap={ic_p2ap:.2f}u Ic_ap2p={ic_ap2p:.2f}u
Mp mid_p wl 0 0 nmos_acc w=0.5u l=0.1u m=1
Vmeas_ap bl_src bl_ap DC 0
Xmtj_ap bl_ap mid_ap s_ap mtj_dyn PARAMS: RP={rp:.2f} TMR0={tmr0:.4f} Vh=0.5 state_init=1 Ic_p2ap={ic_p2ap:.2f}u Ic_ap2p={ic_ap2p:.2f}u
Map mid_ap wl 0 0 nmos_acc w=0.5u l=0.1u m=1
Vmeas_ref bl_src bl_ref DC 0
Rref bl_ref mid_ref 4375
Mref mid_ref wl 0 0 nmos_acc w=0.5u l=0.1u m=1
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran 0.1n 12n uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata {out_txt.name} i(Vmeas_p) i(Vmeas_ap) i(Vmeas_ref)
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
        df = pd.read_csv(out_txt, sep=r"\s+")
        t_ns = df["time"].to_numpy() * 1e9
        mask = (t_ns >= 3.0) & (t_ns <= 10.0)
        return (
            float(np.mean(df["i(Vmeas_p)"].to_numpy()[mask]) * 1e6),
            float(np.mean(df["i(Vmeas_ap)"].to_numpy()[mask]) * 1e6),
            float(np.mean(df["i(Vmeas_ref)"].to_numpy()[mask]) * 1e6),
        )
    finally:
        cir_path.unlink(missing_ok=True)
        out_txt.unlink(missing_ok=True)


def main() -> None:
    # 1. Nominal sense-amp waveform check
    df = pd.read_csv(SIM_FILE, sep=r"\s+")
    t_ns = df["time"].to_numpy() * 1e9
    ip = df["i(Vmeas_p)"].to_numpy() * 1e6
    iap = df["i(Vmeas_ap)"].to_numpy() * 1e6
    iref = df["i(Vmeas_ref)"].to_numpy() * 1e6
    sp = df["v(s_p)"].to_numpy()
    sap = df["v(s_ap)"].to_numpy()

    mask = (t_ns >= 3.0) & (t_ns <= 10.0)
    ip_nom, iap_nom, iref_nom = float(np.mean(ip[mask])), float(np.mean(iap[mask])), float(np.mean(iref[mask]))
    print("=== Day 19: Nominal 1T-1MTJ Sense-Amplifier Read ===")
    print(f"I_P   = {ip_nom:.2f} uA | I_ref = {iref_nom:.2f} uA | Margin(P)  = +{ip_nom - iref_nom:.2f} uA")
    print(f"I_AP  = {iap_nom:.2f} uA | I_ref = {iref_nom:.2f} uA | Margin(AP) = {iap_nom - iref_nom:.2f} uA")
    print(f"Read disturbance: max |ds_P| = {np.max(np.abs(sp)):.2e}, max |ds_AP| = {np.max(np.abs(1 - sap)):.2e}")

    # 2. Gaussian variation model & +/-10% corner check
    samples = sample_gaussian_mtj(100, seed=42)
    print("\n=== Gaussian Variation Model (N=100 preview) ===")
    print(samples.describe().loc[["mean", "std", "min", "max"]].round(2))

    # Worst-case corners:
    # High-R corner (+10% RP, +10% TMR0) shrinks P margin; Low-R corner (-10% RP, -10% TMR0) shrinks AP margin
    ip_hi, iap_hi, iref_c = run_sense_corner(2750.0, 1.65, 108.0, -72.0)
    ip_lo, iap_lo, _ = run_sense_corner(2250.0, 1.35, 92.0, -88.0)
    print("\n=== +/-10% Corner Read Sense Margins ===")
    print(f"High-R corner (+10% RP, +10% TMR0): Margin(P)={ip_hi - iref_c:+.2f} uA, Margin(AP)={iap_hi - iref_c:+.2f} uA")
    print(f"Low-R  corner (-10% RP, -10% TMR0): Margin(P)={ip_lo - iref_c:+.2f} uA, Margin(AP)={iap_lo - iref_c:+.2f} uA")

    # Plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))
    ax1.plot(t_ns, ip, label=f"Bitcell P ($I_P={ip_nom:.1f}\\,\\mu$A)", linewidth=2.0)
    ax1.plot(t_ns, iref, "--", color="black", label=f"Reference $R_{{ref}}=4.375\\,\\mathrm{{k}}\\Omega$ ($I_{{ref}}={iref_nom:.1f}\\,\\mu$A)", linewidth=1.8)
    ax1.plot(t_ns, iap, label=f"Bitcell AP ($I_{{AP}}={iap_nom:.1f}\\,\\mu$A)", linewidth=2.0)
    ax1.set_xlabel("Time (ns)")
    ax1.set_ylabel("Read Current ($\\mu$A)")
    ax1.set_title("Sense-Amplifier Read Currents ($V_{BL}=0.20\\,\\mathrm{V}$)")
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=8.0)

    labels = ["Nominal", "+10% R Corner", "-10% R Corner"]
    m_p = [ip_nom - iref_nom, ip_hi - iref_c, ip_lo - iref_c]
    m_ap = [iref_nom - iap_nom, iref_c - iap_hi, iref_c - iap_lo]
    x = np.arange(len(labels))
    w = 0.35
    ax2.bar(x - w / 2, m_p, w, label="P Sense Margin ($I_P - I_{ref}$)")
    ax2.bar(x + w / 2, m_ap, w, label="AP Sense Margin ($I_{ref} - I_{AP}$)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels)
    ax2.set_ylabel("Sense Current Margin ($\\mu$A)")
    ax2.set_title("Read Sense Margin Degradation at $\\pm 10\\%$ Corners")
    ax2.grid(True, axis="y", alpha=0.3)
    ax2.legend(fontsize=8.5)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "day19_sense_amp_nominal_corners.png", dpi=150)
    plt.close(fig)
    print(f"Saved Day 19 figure to {FIG_DIR}")


if __name__ == "__main__":
    main()
