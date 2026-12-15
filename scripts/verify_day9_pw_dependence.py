"""Day 9 verification script: pulse-width vs overdrive boundary (P->AP & AP->P) and ramp-rate dynamics."""

from pathlib import Path
import subprocess
import tempfile
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
FIG_DIR = ROOT / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)
NGSPICE_EXE = r"C:\msys64\ucrt64\bin\ngspice_con.exe"


def run_pulse_case(i_uA: float, pw_ns: float, state_init: int) -> tuple[bool, float]:
    """Run a single write pulse of amplitude i_uA and width pw_ns; return (converged, final_s)."""
    t1 = 1.0
    t2 = t1 + pw_ns
    tstop = t2 + 4.0
    tstep = min(0.02, max(0.005, pw_ns / 50.0))
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".cir", dir=MODELS_DIR, delete=False
    ) as f:
        out_txt = Path(f.name).with_suffix(".txt")
        f.write(
            f"""* Day 9 PW sweep: I={i_uA}uA, pw={pw_ns}ns, init={state_init}
.include mtj_behav.lib
Ibias 0 v_src PWL(0 0 {t1}n 0 {t1+0.02}n {i_uA}u {t2}n {i_uA}u {t2+0.02}n 0 {tstop}n 0)
Vmeas v_src vp DC 0
Xmtj vp 0 mtj_behav PARAMS: RP=2500 TMR0=1.5 Vh=0.5 state_init={state_init} dyn=2 Ic_p2ap=100u Ic_ap2p=-80u tau0=0.5n theta0=0.05 tau_latch=5.0n k_i=40 Cmtj=2f
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran {tstep}n {tstop}n uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata {out_txt.name} v(Xmtj.s)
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
        s_end = np.nan
        if ok:
            df = pd.read_csv(out_txt, sep=r"\s+")
            s_end = float(df["v(Xmtj.s)"].to_numpy()[-1])
        return ok, s_end
    finally:
        cir_path.unlink(missing_ok=True)
        out_txt.unlink(missing_ok=True)


def run_ramp_rate_test(t_half_ns: float) -> tuple[np.ndarray, np.ndarray]:
    """Run bidirectional triangular current ramp at given half-period t_half_ns (dyn=2)."""
    tstop = 2.0 * t_half_ns
    tstep = max(0.05, tstop / 1000.0)
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".cir", dir=MODELS_DIR, delete=False
    ) as f:
        out_txt = Path(f.name).with_suffix(".txt")
        f.write(
            f"""* Day 9 ramp-rate test: t_half={t_half_ns}ns
.include mtj_behav.lib
Ibias 0 v_src PWL(0 -180u {t_half_ns}n 180u {tstop}n -180u)
Vmeas v_src vp DC 0
Xmtj vp 0 mtj_behav PARAMS: RP=2500 TMR0=1.5 Vh=0.5 state_init=0 dyn=2 Ic_p2ap=100u Ic_ap2p=-80u tau0=0.5n theta0=0.05 tau_latch=5.0n k_i=40 Cmtj=2f
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran {tstep}n {tstop}n uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata {out_txt.name} i(Vmeas) v(Xmtj.r_eff)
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
        return df["i(Vmeas)"].to_numpy() * 1e6, df["v(Xmtj.r_eff)"].to_numpy()
    finally:
        cir_path.unlink(missing_ok=True)
        out_txt.unlink(missing_ok=True)


def main() -> None:
    pws = [0.5, 1.0, 2.0, 3.0, 5.0, 8.0, 12.0]
    p2ap_currents = [90, 120, 150, 200, 250]
    ap2p_currents = [-70, -100, -130, -170, -220]

    grid_p2ap = np.zeros((len(p2ap_currents), len(pws)))
    grid_ap2p = np.zeros((len(ap2p_currents), len(pws)))
    total_runs = 0
    converged_runs = 0

    print("=== Day 9 P -> AP Switching Matrix (dyn=2, state_init=0) ===")
    for i_idx, curr in enumerate(p2ap_currents):
        row_str = []
        for j_idx, pw in enumerate(pws):
            ok, s_end = run_pulse_case(curr, pw, state_init=0)
            total_runs += 1
            if ok:
                converged_runs += 1
            switched = 1.0 if (ok and s_end > 0.95) else 0.0
            grid_p2ap[i_idx, j_idx] = switched
            row_str.append("1" if switched else "0")
        print(f"I = {curr:>4} uA : {' '.join(row_str)}")

    print("\n=== Day 9 AP -> P Switching Matrix (dyn=2, state_init=1) ===")
    for i_idx, curr in enumerate(ap2p_currents):
        row_str = []
        for j_idx, pw in enumerate(pws):
            ok, s_end = run_pulse_case(curr, pw, state_init=1)
            total_runs += 1
            if ok:
                converged_runs += 1
            switched = 1.0 if (ok and s_end < 0.05) else 0.0
            grid_ap2p[i_idx, j_idx] = switched
            row_str.append("1" if switched else "0")
        print(f"I = {curr:>4} uA : {' '.join(row_str)}")

    print(f"\nConvergence: {converged_runs}/{total_runs} pulse simulations converged.")

    # Ramp-rate dynamic coercivity test
    i_fast, r_fast = run_ramp_rate_test(20.0)
    i_med, r_med = run_ramp_rate_test(100.0)
    i_slow, r_slow = run_ramp_rate_test(500.0)

    # Plot 1: Shmoo / Switching Boundary for P->AP and AP->P
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))
    ax1.imshow(grid_p2ap, aspect="auto", origin="lower", cmap="RdYlGn", vmin=0, vmax=1)
    ax1.set_xticks(range(len(pws)))
    ax1.set_xticklabels([str(p) for p in pws])
    ax1.set_yticks(range(len(p2ap_currents)))
    ax1.set_yticklabels([f"+{c}" for c in p2ap_currents])
    ax1.set_xlabel("Pulse Width (ns)")
    ax1.set_ylabel("Write Current ($\\mu$A)")
    ax1.set_title("P $\\rightarrow$ AP Switching Map ($I_{c0}=+100\\,\\mu$A)")
    for i in range(len(p2ap_currents)):
        for j in range(len(pws)):
            ax1.text(j, i, "SW" if grid_p2ap[i, j] else "NO", ha="center", va="center", fontsize=8, fontweight="bold")

    ax2.imshow(grid_ap2p, aspect="auto", origin="lower", cmap="RdYlGn", vmin=0, vmax=1)
    ax2.set_xticks(range(len(pws)))
    ax2.set_xticklabels([str(p) for p in pws])
    ax2.set_yticks(range(len(ap2p_currents)))
    ax2.set_yticklabels([str(c) for c in ap2p_currents])
    ax2.set_xlabel("Pulse Width (ns)")
    ax2.set_ylabel("Write Current ($\\mu$A)")
    ax2.set_title("AP $\\rightarrow$ P Switching Map ($I_{c0}=-80\\,\\mu$A)")
    for i in range(len(ap2p_currents)):
        for j in range(len(pws)):
            ax2.text(j, i, "SW" if grid_ap2p[i, j] else "NO", ha="center", va="center", fontsize=8, fontweight="bold")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "day9_pw_vs_current_shmoo.png", dpi=150)
    plt.close(fig)

    # Plot 2: Dynamic coercivity broadening vs ramp speed
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    ax.plot(i_slow, r_slow / 1e3, label="Slow ramp ($t_{half}=500\\,\\mathrm{ns}$)", linewidth=2.2)
    ax.plot(i_med, r_med / 1e3, label="Medium ramp ($t_{half}=100\\,\\mathrm{ns}$)", linewidth=2.0)
    ax.plot(i_fast, r_fast / 1e3, label="Fast ramp ($t_{half}=20\\,\\mathrm{ns}$)", linewidth=1.8)
    ax.axvline(100, color="tab:red", linestyle=":", linewidth=1.1, label="$I_{c,P\\rightarrow AP}=+100\\,\\mu$A")
    ax.axvline(-80, color="tab:green", linestyle=":", linewidth=1.1, label="$I_{c,AP\\rightarrow P}=-80\\,\\mu$A")
    ax.set_xlabel("MTJ Current $I_{MTJ}$ ($\\mu$A)")
    ax.set_ylabel("Effective Resistance $R_{MTJ}$ ($\\mathrm{k}\\Omega$)")
    ax.set_title("Day 9: Dynamic Coercivity Broadening vs. Ramp Speed (dyn=2)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "day9_dynamic_coercivity.png", dpi=150)
    plt.close(fig)
    print(f"Saved Day 9 figures to {FIG_DIR}")


if __name__ == "__main__":
    main()
