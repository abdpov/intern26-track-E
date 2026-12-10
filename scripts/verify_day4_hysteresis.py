"""Day 4 verification script: hysteretic switching loop & .tran convergence sweep."""

from pathlib import Path
import subprocess
import tempfile
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
SIM_FILE = ROOT / "data" / "sim_hysteresis_tran.txt"
REF_FILE = ROOT / "data" / "ref_hysteresis_R_vs_I.csv"
FIG_DIR = ROOT / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)
NGSPICE_EXE = r"C:\msys64\ucrt64\bin\ngspice_con.exe"


def run_convergence_sweep() -> list[dict]:
    """Run ngspice across varying .tran step sizes and ramp durations."""
    cases = [
        ("0.2n", "1000n", "500n"),
        ("0.5n", "1000n", "500n"),
        ("2.0n", "1000n", "500n"),
        ("5.0n", "1000n", "500n"),
        ("0.5n", "200n",  "100n"),
        ("2.0n", "4000n", "2000n"),
    ]
    results = []
    for tstep, tstop, thalf in cases:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".cir", dir=MODELS_DIR, delete=False
        ) as f:
            out_txt = Path(f.name).with_suffix(".txt")
            f.write(
                f"""* Convergence test: tstep={tstep}, tstop={tstop}
.include mtj_behav.lib
Ibias 0 v_src PWL(0 -150u {thalf} 150u {tstop} -150u)
Vmeas v_src vp DC 0
Xmtj vp 0 mtj_behav PARAMS: RP=2500 TMR0=1.5 Vh=0.5 state_init=0 dyn=1 Ic_p2ap=100u Ic_ap2p=-80u tau_sw=0.5n k_i=40
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran {tstep} {tstop} uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata {out_txt.name} i(Vmeas) v(Xmtj.s)
quit
.endc
.end
"""
            )
            cir_path = Path(f.name)

        try:
            proc = subprocess.run(
                [NGSPICE_EXE, "-b", cir_path.name],
                cwd=MODELS_DIR,
                capture_output=True,
                text=True,
                timeout=30,
            )
            ok = proc.returncode == 0 and out_txt.exists()
            ic_p2ap = ic_ap2p = np.nan
            rows = 0
            if ok:
                df = pd.read_csv(out_txt, sep=r"\s+")
                rows = len(df)
                i_uA = df["i(Vmeas)"].to_numpy() * 1e6
                s = df["v(Xmtj.s)"].to_numpy()
                mid = np.argmax(i_uA)
                idx_up = np.where(s[:mid] >= 0.5)[0]
                idx_dn = np.where(s[mid:] <= 0.5)[0]
                if len(idx_up) > 0:
                    ic_p2ap = i_uA[idx_up[0]]
                if len(idx_dn) > 0:
                    ic_ap2p = i_uA[mid + idx_dn[0]]
            results.append(
                {
                    "tstep": tstep,
                    "tstop": tstop,
                    "converged": ok,
                    "rows": rows,
                    "Ic_P2AP_uA": ic_p2ap,
                    "Ic_AP2P_uA": ic_ap2p,
                }
            )
        finally:
            cir_path.unlink(missing_ok=True)
            out_txt.unlink(missing_ok=True)
    return results


def main() -> None:
    sim = pd.read_csv(SIM_FILE, sep=r"\s+")
    ref = pd.read_csv(REF_FILE)

    t_ns = sim["time"].to_numpy() * 1e9
    v_mtj = sim["v(vp)"].to_numpy()
    i_uA = sim["i(Vmeas)"].to_numpy() * 1e6
    s = sim["v(Xmtj.s)"].to_numpy()
    r_eff = sim["v(Xmtj.r_eff)"].to_numpy()

    mid = np.argmax(i_uA)
    idx_up = np.where(s[:mid] >= 0.5)[0]
    idx_dn = np.where(s[mid:] <= 0.5)[0]
    ic_p2ap = i_uA[idx_up[0]] if len(idx_up) else np.nan
    ic_ap2p = i_uA[mid + idx_dn[0]] if len(idx_dn) else np.nan

    print("=== Day 4 Hysteresis Verification ===")
    print(f"Data rows: {len(sim)}")
    print(f"Extracted Ic (P -> AP): {ic_p2ap:.2f} uA (target: +100.00 uA)")
    print(f"Extracted Ic (AP -> P): {ic_ap2p:.2f} uA (target: -80.00 uA)")

    # Convergence sweep
    conv = run_convergence_sweep()
    print("\n=== Transient Convergence Sweep ===")
    for row in conv:
        print(
            f"tstep={row['tstep']:>5} | tstop={row['tstop']:>6} | "
            f"OK={row['converged']} | rows={row['rows']:>5} | "
            f"Ic_P2AP={row['Ic_P2AP_uA']:.2f} uA | Ic_AP2P={row['Ic_AP2P_uA']:.2f} uA"
        )

    # Plot 1: Hysteresis loop R(I) vs reference CSV
    ref_up = ref[ref["sweep_dir"] == "up"]
    ref_dn = ref[ref["sweep_dir"] == "down"]

    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    ax.plot(i_uA[:mid], r_eff[:mid] / 1e3, label="ngspice P $\\rightarrow$ AP (up)", linewidth=2.2)
    ax.plot(i_uA[mid:], r_eff[mid:] / 1e3, label="ngspice AP $\\rightarrow$ P (down)", linewidth=2.2)
    ax.plot(ref_up["I_mtj_uA"], ref_up["R_mtj_Ohm"] / 1e3, "--", color="black", alpha=0.7, label="Reference CSV (up/down)")
    ax.plot(ref_dn["I_mtj_uA"], ref_dn["R_mtj_Ohm"] / 1e3, "--", color="black", alpha=0.7)
    ax.axvline(100, color="tab:red", linestyle=":", linewidth=1.2, label="$I_{c,P\\rightarrow AP} = +100\\,\\mu$A")
    ax.axvline(-80, color="tab:green", linestyle=":", linewidth=1.2, label="$I_{c,AP\\rightarrow P} = -80\\,\\mu$A")
    ax.set_xlabel("MTJ Current $I_{MTJ}$ ($\\mu$A)")
    ax.set_ylabel("Effective Resistance $R_{MTJ}$ ($\\mathrm{k}\\Omega$)")
    ax.set_title("Day 4: Hysteretic Switching Loop R vs. I (ngspice vs. Reference)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "day4_hysteresis_R_vs_I.png", dpi=150)
    plt.close(fig)

    # Plot 2: Transient waveforms (Current, State s, Resistance)
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(8, 6.5), sharex=True)
    ax1.plot(t_ns, i_uA, color="tab:blue", linewidth=1.8)
    ax1.axhline(100, color="tab:red", linestyle=":", linewidth=1)
    ax1.axhline(-80, color="tab:green", linestyle=":", linewidth=1)
    ax1.set_ylabel("$I_{MTJ}$ ($\\mu$A)")
    ax1.set_title("Day 4: Transient Hysteresis Switching Waveforms")
    ax1.grid(True, alpha=0.3)

    ax2.plot(t_ns, s, color="tab:purple", linewidth=1.8)
    ax2.set_ylabel("State $s$")
    ax2.set_ylim(-0.08, 1.08)
    ax2.grid(True, alpha=0.3)

    ax3.plot(t_ns, r_eff / 1e3, color="tab:orange", linewidth=1.8)
    ax3.set_ylabel("$R_{MTJ}$ ($\\mathrm{k}\\Omega$)")
    ax3.set_xlabel("Time (ns)")
    ax3.grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "day4_transient_switching.png", dpi=150)
    plt.close(fig)
    print(f"\nSaved figures to {FIG_DIR}")


if __name__ == "__main__":
    main()
