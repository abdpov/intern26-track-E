"""Day 18: Compare simplified behavioural ngspice MTJ model against full 3D macrospin LLG-STT."""

from pathlib import Path
import subprocess
import tempfile
import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
FIG_DIR = ROOT / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)
NGSPICE_EXE = r"C:\msys64\ucrt64\bin\ngspice_con.exe"


def simulate_llg_macrospin(i_uA: float, t_max_ns: float = 12.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Integrate normalized 3D macrospin LLG + Slonczewski STT for p-MTJ (Ic0 = 100 uA).

    Uses dimensionless precession time omega_k * t with:
      alpha = 0.02, f_precess = 4.0 GHz (omega_k = 2*pi*4e9 rad/s),
      so tau0 = 1 / (alpha * omega_k) ~ 1.99 ns, scaled to match tau_eff0.
    Normalized STT drive beta = alpha * (I / Ic0).
    """
    alpha = 0.02
    # Choose omega_k such that tau0 = 1/(alpha*omega_k) = 0.5 ns -> omega_k = 1e11 rad/s
    omega_k = 1.0e11
    beta = alpha * (i_uA / 100.0)
    theta0 = 0.05
    m0 = np.array([np.sin(theta0), 0.0, np.cos(theta0)])  # starts near +z (P state)

    def rhs(_t: float, m: np.ndarray) -> np.ndarray:
        mx, my, mz = m
        # Normalized effective field h_eff = (0, 0, mz) from uniaxial PMA
        h = np.array([0.0, 0.0, mz])
        # Torque: -m x h - alpha * m x (m x h) - beta * m x (m x p), with p = (0, 0, -1)
        p = np.array([0.0, 0.0, -1.0])
        mxh = np.cross(m, h)
        mxmxh = np.cross(m, mxh)
        mxmxp = np.cross(m, np.cross(m, p))
        dm_dtau = -(mxh + alpha * mxmxh + beta * mxmxp) / (1.0 + alpha**2)
        return omega_k * dm_dtau

    t_eval = np.linspace(0.0, t_max_ns * 1e-9, 1200)
    sol = solve_ivp(rhs, (0.0, t_max_ns * 1e-9), m0, t_eval=t_eval, rtol=1e-7, atol=1e-9)
    mz = sol.y[2]
    mx = sol.y[0]
    s_llg = 0.5 * (1.0 - mz)  # 0 = P (+z), 1 = AP (-z)
    return sol.t * 1e9, s_llg, mx


def simulate_ngspice_step(i_uA: float, t_max_ns: float = 12.0) -> tuple[np.ndarray, np.ndarray]:
    """Run ngspice dyn=2 step pulse for comparison with LLG."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".cir", dir=MODELS_DIR, delete=False
    ) as f:
        out_txt = Path(f.name).with_suffix(".txt")
        f.write(
            f"""* Day 18 LLG comparison step: I={i_uA}uA
.include mtj_library.lib
Ibias 0 vp PWL(0 {i_uA}u {t_max_ns}n {i_uA}u)
Xmtj vp 0 mtj_pmtj_base PARAMS: state_init=0 dyn=2 Ic_p2ap=100u tau0=0.5n
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran 0.02n {t_max_ns}n uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata {out_txt.name} v(Xmtj.Xcore.s)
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
        return df["time"].to_numpy() * 1e9, df["v(Xmtj.Xcore.s)"].to_numpy()
    finally:
        cir_path.unlink(missing_ok=True)
        out_txt.unlink(missing_ok=True)


def run_ramp_ic_convergence() -> list[dict]:
    """Measure apparent Ic_P2AP across ramp durations (0.5 us to 10 us)."""
    results = []
    for t_half_us in [0.5, 2.0, 5.0, 10.0]:
        tstop_us = 2.0 * t_half_us
        tstep_ns = max(0.5, t_half_us * 2.0)
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".cir", dir=MODELS_DIR, delete=False
        ) as f:
            out_txt = Path(f.name).with_suffix(".txt")
            f.write(
                f"""* Day 18 ramp speed Ic convergence: t_half={t_half_us}u
.include mtj_library.lib
Ibias 0 v_src PWL(0 -150u {t_half_us}u 150u {tstop_us}u -150u)
Vmeas v_src vp DC 0
Xmtj vp 0 mtj_pmtj_base PARAMS: state_init=0 dyn=2
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran {tstep_ns}n {tstop_us}u uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata {out_txt.name} i(Vmeas) v(Xmtj.Xcore.s)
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
            i_uA = df["i(Vmeas)"].to_numpy() * 1e6
            s = df["v(Xmtj.Xcore.s)"].to_numpy()
            mid = np.argmax(i_uA)
            idx = np.where(s[:mid] >= 0.5)[0]
            ic_app = float(i_uA[idx[0]]) if len(idx) else np.nan
            results.append(
                {
                    "t_half_us": t_half_us,
                    "Ic_apparent_uA": ic_app,
                    "err_vs_113_66_pct": abs(ic_app - 113.66) / 113.66 * 100.0,
                }
            )
        finally:
            cir_path.unlink(missing_ok=True)
            out_txt.unlink(missing_ok=True)
    return results


def main() -> None:
    # 1. LLG vs Behavioural comparison at 180 uA (1.8x Ic0)
    t_llg, s_llg, mx_llg = simulate_llg_macrospin(180.0, t_max_ns=12.0)
    t_ng, s_ng = simulate_ngspice_step(180.0, t_max_ns=12.0)

    # Interpolate ngspice onto t_llg to measure trajectory RMSE
    s_ng_i = np.interp(t_llg, t_ng, s_ng)
    traj_rmse = float(np.sqrt(np.mean((s_llg - s_ng_i) ** 2)))

    t50_llg = float(t_llg[np.where(s_llg >= 0.5)[0][0]])
    t50_ng = float(t_ng[np.where(s_ng >= 0.5)[0][0]])

    print("=== Day 18: Full 3D LLG vs. Behavioural Model (I = 180 uA) ===")
    print(f"LLG 3D macrospin t_50% : {t50_llg:.3f} ns")
    print(f"ngspice dyn=2    t_50% : {t50_ng:.3f} ns")
    print(f"Trajectory RMSE(s)     : {traj_rmse:.4f}")

    # 2. Ramp-rate convergence to quasi-static Ic0
    ramp_res = run_ramp_ic_convergence()
    print("\n=== Ramp-Rate Convergence to Quasi-Static Ic (mtj_pmtj_base) ===")
    for r in ramp_res:
        print(
            f"t_half = {r['t_half_us']:4.1f} us | Ic_app = {r['Ic_apparent_uA']:.2f} uA | "
            f"Lag vs static = {r['err_vs_113_66_pct']:.2f}%"
        )

    # Plot 1: LLG vs Behavioural (showing precessional incubation & ringing)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))
    ax1.plot(t_llg, s_llg, linewidth=2.0, label=f"Full 3D LLG-STT ($t_{{50\\%}}={t50_llg:.2f}\\,\\mathrm{{ns}}$)")
    ax1.plot(t_ng, s_ng, "--", linewidth=2.0, label=f"ngspice `dyn=2` ($t_{{50\\%}}={t50_ng:.2f}\\,\\mathrm{{ns}}$)")
    ax1.plot(t_llg, 0.5 + 0.4 * mx_llg, ":", alpha=0.6, label="LLG precession $m_x(t)$ (scaled)")
    ax1.set_xlabel("Time (ns)")
    ax1.set_ylabel("Normalized State $s = (1 - m_z)/2$")
    ax1.set_title("LLG Precessional Incubation vs. Monotonic Behavioural Model")
    ax1.set_ylim(-0.08, 1.08)
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=8.5)

    df_r = pd.DataFrame(ramp_res)
    ax2.plot(df_r["t_half_us"], df_r["Ic_apparent_uA"], "o-", linewidth=2.0, label="ngspice apparent $I_c$")
    ax2.axhline(113.66, color="black", linestyle="--", label="Calibrated static $I_{c0} = 113.66\\,\\mu\\mathrm{A}$")
    ax2.set_xlabel("Triangular Ramp Half-Period $t_{half}$ ($\\mu$s)")
    ax2.set_ylabel("Apparent Switching Current $I_c$ ($\\mu$A)")
    ax2.set_title("Dynamic Coercivity Lag vs. Quasi-Static Convergence")
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=8.5)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "day18_llg_vs_behavioural_limitations.png", dpi=150)
    plt.close(fig)
    print(f"\nSaved Day 18 figure to {FIG_DIR}")


if __name__ == "__main__":
    main()
