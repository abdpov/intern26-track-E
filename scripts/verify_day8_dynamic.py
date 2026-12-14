"""Day 8 verification script: Sun/Koch switching delay vs overdrive, pulse rejection, and Cmtj."""

from pathlib import Path
import subprocess
import tempfile
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
PULSE_FILE = ROOT / "data" / "sim_day8_pulse_test.txt"
FIG_DIR = ROOT / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)
NGSPICE_EXE = r"C:\msys64\ucrt64\bin\ngspice_con.exe"

TAU0 = 0.5e-9
THETA0 = 0.05
IC_P2AP = 100e-6
TAU_EFF0 = TAU0 * np.log(np.pi / (2.0 * THETA0))


def measure_switching_delay(currents_uA: list[float]) -> list[dict]:
    """Run step-current pulses in ngspice (dyn=2) and extract 10%->90% and 50% switching times."""
    rows = []
    for i_uA in currents_uA:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".cir", dir=MODELS_DIR, delete=False
        ) as f:
            out_txt = Path(f.name).with_suffix(".txt")
            f.write(
                f"""* Overdrive switching delay test: I={i_uA}uA
.include mtj_behav.lib
Ibias 0 v_src PWL(0 0 1n 0 1.05n {i_uA}u 25n {i_uA}u)
Vmeas v_src vp DC 0
Xmtj vp 0 mtj_behav PARAMS: RP=2500 TMR0=1.5 Vh=0.5 state_init=0 dyn=2 Ic_p2ap=100u Ic_ap2p=-80u tau0=0.5n theta0=0.05 tau_latch=5.0n k_i=40 Cmtj=2f
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran 0.02n 25n uic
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
            t50_ns = np.nan
            t_ana_ns = (TAU_EFF0 / ((i_uA * 1e-6) / IC_P2AP - 1.0)) * 1e9
            if ok:
                df = pd.read_csv(out_txt, sep=r"\s+")
                t_ns = df["time"].to_numpy() * 1e9
                s = df["v(Xmtj.s)"].to_numpy()
                idx50 = np.where(s >= 0.5)[0]
                if len(idx50) > 0:
                    t50_ns = float(t_ns[idx50[0]] - 1.025)
            rows.append(
                {
                    "I_uA": i_uA,
                    "overdrive": i_uA / 100.0,
                    "t50_sim_ns": t50_ns,
                    "tau_sw_ana_ns": float(t_ana_ns),
                }
            )
        finally:
            cir_path.unlink(missing_ok=True)
            out_txt.unlink(missing_ok=True)
    return rows


def compare_cmtj_edges() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compare high-speed voltage edge with Cmtj=0 vs Cmtj=5f."""
    traces = {}
    for c_val in ["0f", "5f"]:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".cir", dir=MODELS_DIR, delete=False
        ) as f:
            out_txt = Path(f.name).with_suffix(".txt")
            f.write(
                f"""* Cmtj edge test: Cmtj={c_val}
.include mtj_behav.lib
Ibias 0 v_src PWL(0 0 0.2n 0 0.25n 150u 1.0n 150u)
Vmeas v_src vp DC 0
Xmtj vp 0 mtj_behav PARAMS: RP=2500 TMR0=1.5 Vh=0.5 state_init=0 dyn=2 Ic_p2ap=100u Ic_ap2p=-80u tau0=0.5n theta0=0.05 tau_latch=5.0n k_i=40 Cmtj={c_val}
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran 0.005n 1.0n uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata {out_txt.name} v(vp)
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
            traces[c_val] = (df["time"].to_numpy() * 1e9, df["v(vp)"].to_numpy() * 1e3)
        finally:
            cir_path.unlink(missing_ok=True)
            out_txt.unlink(missing_ok=True)
    t_grid = np.linspace(0.0, 1.0, 401)
    v0 = np.interp(t_grid, traces["0f"][0], traces["0f"][1])
    v5 = np.interp(t_grid, traces["5f"][0], traces["5f"][1])
    return t_grid, v0, v5


def main() -> None:
    # 1. Analyze pulse-rejection testbench
    df_p = pd.read_csv(PULSE_FILE, sep=r"\s+")
    t_ns = df_p["time"].to_numpy() * 1e9
    i_uA = df_p["i(Vmeas)"].to_numpy() * 1e6
    s = df_p["v(Xmtj.s)"].to_numpy()
    r_eff = df_p["v(Xmtj.r_eff)"].to_numpy()

    s_after_sub = float(s[np.argmin(np.abs(t_ns - 24.0))])
    s_after_narrow = float(s[np.argmin(np.abs(t_ns - 30.0))])
    s_after_write = float(s[np.argmin(np.abs(t_ns - 41.0))])
    s_after_reset = float(s[np.argmin(np.abs(t_ns - 56.0))])

    print("=== Day 8 Pulse-Rejection & Latching Verification (dyn=2) ===")
    print(f"After 20ns sub-threshold (+90uA) : s = {s_after_sub:.6f} (expected ~0)")
    print(f"After 0.5ns narrow (+150uA)      : s = {s_after_narrow:.6f} (expected ~0)")
    print(f"After 6ns write (+200uA)         : s = {s_after_write:.6f} (expected ~1)")
    print(f"After 8ns reset (-160uA)         : s = {s_after_reset:.6f} (expected ~0)")

    # 2. Overdrive switching delay sweep
    currents = [120, 140, 160, 180, 200, 250, 300]
    sweep = measure_switching_delay(currents)
    print("\n=== Day 8 Overdrive Switching Delay (Sun/Koch) ===")
    for r in sweep:
        print(
            f"I={r['I_uA']:>3} uA (I/Ic={r['overdrive']:.2f}) | "
            f"t_50%(sim)={r['t50_sim_ns']:.3f} ns | tau_sw(analytical)={r['tau_sw_ana_ns']:.3f} ns"
        )

    # 3. Cmtj transient edge comparison
    t_edge, v_c0, v_c5 = compare_cmtj_edges()

    # Plot 1: tau_sw vs overdrive current
    df_sw = pd.DataFrame(sweep)
    i_fine = np.linspace(115, 310, 200)
    tau_fine = (TAU_EFF0 / ((i_fine * 1e-6) / IC_P2AP - 1.0)) * 1e9

    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    ax.plot(i_fine, tau_fine, "--", color="black", label="Sun/Koch analytical $\\tau_{sw} = \\tau_0 \\ln(\\pi/2\\theta_0) / (I/I_{c0}-1)$")
    ax.plot(df_sw["I_uA"], df_sw["t50_sim_ns"], "o-", linewidth=2, markersize=6, label="ngspice simulated $t_{50\\%}$ (dyn=2)")
    ax.set_xlabel("Write Current $I_{write}$ ($\\mu$A)")
    ax.set_ylabel("Switching Time (ns)")
    ax.set_title("Day 8: Switching Delay vs. Overdrive Current (Sun/Koch Model)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "day8_tau_sw_vs_current.png", dpi=150)
    plt.close(fig)

    # Plot 2: Pulse rejection + Cmtj edge
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))
    ax1_r = ax1.twinx()
    l1 = ax1.plot(t_ns, i_uA, color="tab:blue", linewidth=1.5, label="$I_{MTJ}$ ($\\mu$A)")
    l2 = ax1_r.plot(t_ns, s, color="tab:red", linewidth=2.0, label="State $s$")
    ax1.axhline(100, color="gray", linestyle=":", linewidth=1)
    ax1.set_xlabel("Time (ns)")
    ax1.set_ylabel("Current ($\\mu$A)", color="tab:blue")
    ax1_r.set_ylabel("State $s$", color="tab:red")
    ax1_r.set_ylim(-0.08, 1.08)
    ax1.set_title("Sub-threshold & Ultra-Narrow Pulse Rejection")
    ax1.grid(True, alpha=0.3)
    lines = l1 + l2
    ax1.legend(lines, [l.get_label() for l in lines], loc="upper right", fontsize=8.5)

    ax2.plot(t_edge, v_c0, "--", label="$C_{mtj} = 0\\,\\mathrm{fF}$ (ideal)", linewidth=1.8)
    ax2.plot(t_edge, v_c5, label="$C_{mtj} = 5\\,\\mathrm{fF}$ (parasitic RC)", linewidth=2.0)
    ax2.set_xlabel("Time (ns)")
    ax2.set_ylabel("$V_{MTJ}$ (mV)")
    ax2.set_title("High-Speed Edge Shaping by Parasitic $C_{mtj}$")
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=8.5)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "day8_pulse_rejection_and_cmtj.png", dpi=150)
    plt.close(fig)
    print(f"\nSaved Day 8 figures to {FIG_DIR}")


if __name__ == "__main__":
    main()
