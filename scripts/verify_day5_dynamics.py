"""Day 5 verification script: voltage-ramp I-V hysteresis & pulse-width/step convergence."""

from pathlib import Path
import subprocess
import tempfile
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
VRAMP_FILE = ROOT / "data" / "sim_hysteresis_vramp.txt"
FIG_DIR = ROOT / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)
NGSPICE_EXE = r"C:\msys64\ucrt64\bin\ngspice_con.exe"


def run_pulse_width_sweep() -> tuple[list[dict], dict[str, tuple[np.ndarray, np.ndarray]]]:
    """Test P->AP (+130 uA) and AP->P (-110 uA) pulsed switching across pulse widths."""
    cases = [
        ("1n",  "0.05n", "10n"),
        ("2n",  "0.05n", "12n"),
        ("5n",  "0.1n",  "20n"),
        ("10n", "0.2n",  "30n"),
        ("50n", "0.5n",  "120n"),
    ]
    summary = []
    traces = {}
    for pw, tstep, tstop in cases:
        pw_ns = float(pw.rstrip("n"))
        t1 = 2.0
        t2 = t1 + pw_ns
        t3 = t2 + 2.0
        t4 = t3 + pw_ns
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".cir", dir=MODELS_DIR, delete=False
        ) as f:
            out_txt = Path(f.name).with_suffix(".txt")
            f.write(
                f"""* Pulse-width convergence test: pw={pw}, tstep={tstep}
.include mtj_behav.lib
Ibias 0 v_src PWL(0 0 {t1}n 0 {t1+0.1}n 130u {t2}n 130u {t2+0.1}n 0 {t3}n 0 {t3+0.1}n -110u {t4}n -110u {t4+0.1}n 0 {tstop} 0)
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
            s_after_write1 = s_after_write2 = np.nan
            if ok:
                df = pd.read_csv(out_txt, sep=r"\s+")
                t_ns = df["time"].to_numpy() * 1e9
                s = df["v(Xmtj.s)"].to_numpy()
                idx_mid = np.argmin(np.abs(t_ns - (t2 + 1.0)))
                s_after_write1 = s[idx_mid]
                s_after_write2 = s[-1]
                traces[pw] = (t_ns, s)
            summary.append(
                {
                    "pw": pw,
                    "tstep": tstep,
                    "converged": ok,
                    "s_after_P2AP": s_after_write1,
                    "s_after_AP2P": s_after_write2,
                    "switched_cleanly": ok and (s_after_write1 > 0.99) and (s_after_write2 < 0.01),
                }
            )
        finally:
            cir_path.unlink(missing_ok=True)
            out_txt.unlink(missing_ok=True)
    return summary, traces


def main() -> None:
    sim = pd.read_csv(VRAMP_FILE, sep=r"\s+")
    v_mtj = sim["v(vp)"].to_numpy()
    i_uA = sim["i(Vmeas)"].to_numpy() * 1e6
    s = sim["v(Xmtj.s)"].to_numpy()
    r_eff = sim["v(Xmtj.r_eff)"].to_numpy()

    mid = np.argmax(v_mtj)
    idx_up = np.where(s[:mid] >= 0.5)[0]
    idx_dn = np.where(s[mid:] <= 0.5)[0]

    vc_p2ap = v_mtj[idx_up[0]] if len(idx_up) else np.nan
    ic_p2ap = i_uA[idx_up[0]] if len(idx_up) else np.nan
    vc_ap2p = v_mtj[mid + idx_dn[0]] if len(idx_dn) else np.nan
    ic_ap2p = i_uA[mid + idx_dn[0]] if len(idx_dn) else np.nan

    print("=== Day 5 Voltage-Ramp Hysteresis Verification ===")
    print(f"Data rows: {len(sim)}")
    print(f"P -> AP threshold: Vc = {vc_p2ap:+.4f} V (theory +0.2500 V), Ic = {ic_p2ap:+.2f} uA")
    print(f"AP -> P threshold: Vc = {vc_ap2p:+.4f} V, Ic = {ic_ap2p:+.2f} uA")

    summary, traces = run_pulse_width_sweep()
    print("\n=== Pulse-Width & Step-Size Convergence ===")
    for row in summary:
        print(
            f"PW={row['pw']:>4} | tstep={row['tstep']:>5} | OK={row['converged']} | "
            f"s(P->AP)={row['s_after_P2AP']:.4f} | s(AP->P)={row['s_after_AP2P']:.4f} | "
            f"Clean={row['switched_cleanly']}"
        )

    # Plot 1: Voltage-ramp I-V and R-V hysteresis
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5))
    ax1.plot(v_mtj[:mid], i_uA[:mid], label="Upward sweep (-0.6V $\\rightarrow$ +0.6V)", linewidth=2)
    ax1.plot(v_mtj[mid:], i_uA[mid:], label="Downward sweep (+0.6V $\\rightarrow$ -0.6V)", linewidth=2)
    ax1.axhline(100, color="tab:red", linestyle=":", linewidth=1, label="$I_{c,P\\rightarrow AP}=+100\\,\\mu$A")
    ax1.axhline(-80, color="tab:green", linestyle=":", linewidth=1, label="$I_{c,AP\\rightarrow P}=-80\\,\\mu$A")
    ax1.set_xlabel("MTJ Voltage $V_{MTJ}$ (V)")
    ax1.set_ylabel("MTJ Current $I_{MTJ}$ ($\\mu$A)")
    ax1.set_title("Day 5: Pinched I-V Hysteresis Loop (Voltage Ramp)")
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=8.5)

    ax2.plot(v_mtj[:mid], r_eff[:mid] / 1e3, label="Upward sweep (P $\\rightarrow$ AP)", linewidth=2)
    ax2.plot(v_mtj[mid:], r_eff[mid:] / 1e3, label="Downward sweep (AP $\\rightarrow$ P)", linewidth=2)
    ax2.set_xlabel("MTJ Voltage $V_{MTJ}$ (V)")
    ax2.set_ylabel("Effective Resistance $R_{MTJ}$ ($\\mathrm{k}\\Omega$)")
    ax2.set_title("Day 5: R vs. V Hysteresis with TMR Roll-Off")
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=8.5)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "day5_vramp_iv_hysteresis.png", dpi=150)
    plt.close(fig)

    # Plot 2: Pulse-width switching response
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    for pw, (t_ns, s_tr) in traces.items():
        if float(pw.rstrip("n")) <= 10.0:
            ax.plot(t_ns, s_tr, label=f"PW = {pw}", linewidth=1.8)
    ax.set_xlabel("Time (ns)")
    ax.set_ylabel("Normalized State $s$ (0=P, 1=AP)")
    ax.set_title("Day 5: Pulsed Switching & Latching vs. Pulse Width")
    ax.set_ylim(-0.08, 1.08)
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG_DIR / "day5_pulse_width_convergence.png", dpi=150)
    plt.close(fig)
    print(f"\nSaved figures to {FIG_DIR}")


if __name__ == "__main__":
    main()
