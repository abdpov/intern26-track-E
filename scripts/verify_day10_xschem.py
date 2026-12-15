"""Day 10 verification script: netlist parameterized Xschem schematic, run ngspice, and plot."""

from pathlib import Path
import subprocess
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
SCH_DIR = ROOT / "schematics"
DATA_DIR = ROOT / "data"
FIG_DIR = ROOT / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)
NGSPICE_EXE = r"C:\msys64\ucrt64\bin\ngspice_con.exe"


def main() -> None:
    # 1. Generate SPICE netlist directly from Xschem in WSL
    wsl_sch = "/mnt/c/Users/User/mtj-ngspice-model/schematics"
    netlist_cmd = f"cd {wsl_sch} && xschem -n -q -x -o ../data tb_mtj_day10_param.sch"
    proc_x = subprocess.run(
        ["wsl", "-e", "bash", "-c", netlist_cmd],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    if proc_x.stderr.strip():
        print("Xschem stderr:", proc_x.stderr.strip())

    spice_path = DATA_DIR / "tb_mtj_day10_param.spice"
    assert spice_path.exists(), "Xschem failed to generate .spice netlist"

    # 2. Run ngspice directly on the Xschem-generated netlist (from schematics/ so ../models resolves)
    proc_ng = subprocess.run(
        [NGSPICE_EXE, "-b", str(spice_path)],
        cwd=SCH_DIR,
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    print(proc_ng.stdout.strip())

    # 3. Parse and verify outputs
    df = pd.read_csv(DATA_DIR / "sim_day10_xschem_param.txt", sep=r"\s+")
    t_ns = df["time"].to_numpy() * 1e9
    vp1 = df["v(vp1)"].to_numpy() * 1e3
    s1 = df["v(s1)"].to_numpy()
    vp2 = df["v(vp2)"].to_numpy() * 1e3
    s2 = df["v(s2)"].to_numpy()

    idx1 = np.where(s1 >= 0.5)[0]
    idx2 = np.where(s2 >= 0.5)[0]
    t50_1 = float(t_ns[idx1[0]] - 2.025) if len(idx1) else np.nan
    t50_2 = float(t_ns[idx2[0]] - 2.025) if len(idx2) else np.nan

    print("=== Day 10 Xschem Parameterized Multi-Device Verification ===")
    print(f"Baseline MTJ (RP=2.5k, Ic=100u, tau0=0.5n): t_50% = {t50_1:.3f} ns, s_end = {s1[-1]:.4f}")
    print(f"Fast/High-TMR MTJ (RP=4.0k, Ic=70u, tau0=0.3n): t_50% = {t50_2:.3f} ns, s_end = {s2[-1]:.4f}")

    # Plot comparison
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.0, 5.8), sharex=True)
    ax1.plot(t_ns, s1, label="Baseline `mtj_dyn` ($R_P=2.5\\,\\mathrm{k}\\Omega, I_c=100\\,\\mu\\mathrm{A}, \\tau_0=0.5\\,\\mathrm{ns}$)", linewidth=2.0)
    ax1.plot(t_ns, s2, label="Fast/High-TMR `mtj_dyn` ($R_P=4.0\\,\\mathrm{k}\\Omega, I_c=70\\,\\mu\\mathrm{A}, \\tau_0=0.3\\,\\mathrm{ns}$)", linewidth=2.0)
    ax1.axhline(0.5, color="gray", linestyle=":", linewidth=1)
    ax1.set_ylabel("State Monitor `state_out`")
    ax1.set_ylim(-0.08, 1.08)
    ax1.set_title("Day 10: Multi-Device Parameterized Xschem Netlist Simulation")
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=8.5)

    ax2.plot(t_ns, vp1, label="$V_{MTJ}$ Baseline (mV)", linewidth=1.8)
    ax2.plot(t_ns, vp2, label="$V_{MTJ}$ Fast/High-TMR (mV)", linewidth=1.8)
    ax2.set_xlabel("Time (ns)")
    ax2.set_ylabel("Terminal Voltage (mV)")
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=8.5)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "day10_xschem_param_devices.png", dpi=150)
    plt.close(fig)
    print(f"Saved Day 10 figure to {FIG_DIR}")


if __name__ == "__main__":
    main()
