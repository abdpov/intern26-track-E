"""Day 13-14 Weekly Checkpoint: bidirectional tau_sw(I) validation & solver convergence comparison."""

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

TAU0 = 0.5e-9
THETA0 = 0.05
TAU_EFF0 = TAU0 * np.log(np.pi / (2.0 * THETA0))


def extract_switching_times(
    currents_uA: list[float], ic_uA: float, state_init: int
) -> pd.DataFrame:
    """Extract t_50% and t_90% switching times across write currents for P->AP or AP->P."""
    rows = []
    for curr in currents_uA:
        tstop = 40.0 if abs(curr / ic_uA) < 1.25 else 25.0
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".cir", dir=MODELS_DIR, delete=False
        ) as f:
            out_txt = Path(f.name).with_suffix(".txt")
            f.write(
                f"""* Day 13-14 tau_sw extraction: I={curr}uA, init={state_init}
.include mtj_behav.lib
Ibias 0 v_src PWL(0 0 1n 0 1.05n {curr}u {tstop}n {curr}u)
Vmeas v_src vp DC 0
Xmtj vp 0 state_out mtj_dyn PARAMS: RP=2500 TMR0=1.5 Vh=0.5 state_init={state_init} Ic_p2ap=100u Ic_ap2p=-80u tau0=0.5n theta0=0.05 tau_latch=5.0n k_i=40 Cmtj=2f
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran 0.02n {tstop}n uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata {out_txt.name} v(state_out)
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
            t50 = t90 = np.nan
            if proc.returncode == 0 and out_txt.exists():
                df = pd.read_csv(out_txt, sep=r"\s+")
                t_ns = df["time"].to_numpy() * 1e9
                s = df["v(state_out)"].to_numpy()
                if state_init == 0:
                    i50 = np.where(s >= 0.5)[0]
                    i90 = np.where(s >= 0.9)[0]
                else:
                    i50 = np.where(s <= 0.5)[0]
                    i90 = np.where(s <= 0.1)[0]
                if len(i50):
                    t50 = float(t_ns[i50[0]] - 1.025)
                if len(i90):
                    t90 = float(t_ns[i90[0]] - 1.025)
            tau_ana = (TAU_EFF0 / (curr / ic_uA - 1.0)) * 1e9
            rows.append(
                {
                    "I_uA": curr,
                    "abs_I_uA": abs(curr),
                    "overdrive": curr / ic_uA,
                    "t50_ns": t50,
                    "t90_ns": t90,
                    "tau_ana_ns": float(tau_ana),
                }
            )
        finally:
            cir_path.unlink(missing_ok=True)
            out_txt.unlink(missing_ok=True)
    return pd.DataFrame(rows)


def test_solver_settings() -> list[dict]:
    """Compare ngspice solver settings on stiff 1T-1MTJ Write-1 + Write-0 transitions."""
    configs = [
        ("gear", "1e-6", "1e-12", "1e-9"),
        ("trap", "1e-6", "1e-12", "1e-9"),
        ("gear", "1e-3", "1e-12", "1e-9"),
    ]
    results = []
    for method, reltol, abstol, vntol in configs:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".cir", dir=MODELS_DIR, delete=False
        ) as f:
            out_txt = Path(f.name).with_suffix(".txt")
            f.write(
                f"""* Solver comparison: method={method}, reltol={reltol}
.include mtj_behav.lib
.include nmos_access.lib
Vbl bl 0 PWL(0 0 2n 0 2.05n 1.0 10n 1.0 10.05n 0 24n 0)
Vwl wl 0 PWL(0 0 2n 0 2.05n 1.6 10n 1.6 10.05n 0 13n 0 13.05n 1.6 21n 1.6 21.05n 0 24n 0)
Vsl sl 0 PWL(0 0 13n 0 13.05n 1.2 21n 1.2 21.05n 0 24n 0)
Xmtj bl mid state_out mtj_dyn PARAMS: RP=2500 TMR0=1.5 Vh=0.5 state_init=0 Ic_p2ap=100u Ic_ap2p=-80u tau0=0.5n Cmtj=2f
M1 mid wl sl 0 nmos_acc w=0.5u l=0.1u m=1
.options reltol={reltol} abstol={abstol} vntol={vntol} method={method}
.tran 0.02n 24n uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata {out_txt.name} v(state_out)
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
            rows = 0
            s_mid = s_end = np.nan
            if ok:
                df = pd.read_csv(out_txt, sep=r"\s+")
                rows = len(df)
                t_ns = df["time"].to_numpy() * 1e9
                s = df["v(state_out)"].to_numpy()
                s_mid = float(s[np.argmin(np.abs(t_ns - 11.5))])
                s_end = float(s[-1])
            results.append(
                {
                    "method": method,
                    "reltol": reltol,
                    "ok": ok,
                    "rows": rows,
                    "s_after_W1": s_mid,
                    "s_after_W0": s_end,
                }
            )
        finally:
            cir_path.unlink(missing_ok=True)
            out_txt.unlink(missing_ok=True)
    return results


def main() -> None:
    df_p2ap = extract_switching_times([120, 140, 160, 180, 200, 250, 300], 100.0, 0)
    df_ap2p = extract_switching_times([-95, -110, -130, -150, -175, -200, -250], -80.0, 1)

    print("=== Day 13-14 P -> AP Switching Delay ===")
    print(df_p2ap.to_string(index=False))
    print("\n=== Day 13-14 AP -> P Switching Delay ===")
    print(df_ap2p.to_string(index=False))

    solvers = test_solver_settings()
    print("\n=== Solver Convergence Comparison ===")
    for r in solvers:
        print(
            f"method={r['method']:4s} | reltol={r['reltol']} | OK={r['ok']} | "
            f"rows={r['rows']} | s(W1)={r['s_after_W1']:.4f} | s(W0)={r['s_after_W0']:.4f}"
        )

    # Plot: Week 2 Validation (tau_sw vs I_write and 1/t_50% vs I_write)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5))

    i_p_fine = np.linspace(115, 310, 200)
    tau_p_fine = (TAU_EFF0 / (i_p_fine / 100.0 - 1.0)) * 1e9
    i_n_fine = np.linspace(92, 260, 200)
    tau_n_fine = (TAU_EFF0 / (i_n_fine / 80.0 - 1.0)) * 1e9

    ax1.plot(i_p_fine, tau_p_fine, "--", color="tab:blue", alpha=0.7, label="Sun/Koch P$\\rightarrow$AP analytical")
    ax1.plot(df_p2ap["abs_I_uA"], df_p2ap["t50_ns"], "o-", color="tab:blue", label="ngspice P$\\rightarrow$AP ($t_{50\\%}$)")
    ax1.plot(i_n_fine, tau_n_fine, "--", color="tab:red", alpha=0.7, label="Sun/Koch AP$\\rightarrow$P analytical")
    ax1.plot(df_ap2p["abs_I_uA"], df_ap2p["t50_ns"], "s-", color="tab:red", label="ngspice AP$\\rightarrow$P ($t_{50\\%}$)")
    ax1.set_xlabel("Write Current Magnitude $|I_{write}|$ ($\\mu$A)")
    ax1.set_ylabel("Switching Delay (ns)")
    ax1.set_title("Week 2 Validation: Switching Delay vs. Current")
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=8.0)

    ax2.plot(df_p2ap["abs_I_uA"], 1.0 / df_p2ap["t50_ns"], "o-", color="tab:blue", label="ngspice P$\\rightarrow$AP ($1/t_{50\\%}$)")
    ax2.plot(df_ap2p["abs_I_uA"], 1.0 / df_ap2p["t50_ns"], "s-", color="tab:red", label="ngspice AP$\\rightarrow$P ($1/t_{50\\%}$)")
    ax2.set_xlabel("Write Current Magnitude $|I_{write}|$ ($\\mu$A)")
    ax2.set_ylabel("Switching Speed $1 / t_{50\\%}$ ($\\mathrm{ns}^{-1}$)")
    ax2.set_title("Linear Speed vs. Overdrive Scaling ($1/\\tau_{sw} \\propto I - I_{c0}$)")
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=8.5)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "week2_tau_sw_validation.png", dpi=150)
    plt.close(fig)
    print(f"\nSaved Week 2 validation figure to {FIG_DIR}")


if __name__ == "__main__":
    main()
