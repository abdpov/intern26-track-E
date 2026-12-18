"""Day 12 verification script: 1T-1MTJ WL/BL/SL amplitude & pulse-duration (2-20 ns) margin maps."""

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


def run_1t1mtj_pulse(
    v_wl: float, v_bl: float, v_sl: float, pw_ns: float, state_init: int
) -> tuple[bool, float, float]:
    """Run a single 1T-1MTJ pulse and return (converged, final_s, max_abs_i_uA)."""
    t1 = 1.0
    t2 = t1 + pw_ns
    tstop = t2 + 3.0
    tstep = min(0.05, max(0.01, pw_ns / 100.0))
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".cir", dir=MODELS_DIR, delete=False
    ) as f:
        out_txt = Path(f.name).with_suffix(".txt")
        f.write(
            f"""* Day 12 1T-1MTJ sweep: WL={v_wl}, BL={v_bl}, SL={v_sl}, pw={pw_ns}n, init={state_init}
.include mtj_behav.lib
.include nmos_access.lib
Vbl bl_src 0 PWL(0 0 {t1}n 0 {t1+0.05}n {v_bl} {t2}n {v_bl} {t2+0.05}n 0 {tstop}n 0)
Vwl wl 0 PWL(0 0 {t1}n 0 {t1+0.05}n {v_wl} {t2}n {v_wl} {t2+0.05}n 0 {tstop}n 0)
Vsl sl 0 PWL(0 0 {t1}n 0 {t1+0.05}n {v_sl} {t2}n {v_sl} {t2+0.05}n 0 {tstop}n 0)
Vmeas bl_src bl DC 0
Xmtj bl mid state_out mtj_dyn PARAMS: RP=2500 TMR0=1.5 Vh=0.5 state_init={state_init} Ic_p2ap=100u Ic_ap2p=-80u tau0=0.5n Cmtj=2f
M1 mid wl sl 0 nmos_acc w=0.5u l=0.1u m=1
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran {tstep}n {tstop}n uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata {out_txt.name} i(Vmeas) v(state_out)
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
        if not ok:
            return False, np.nan, np.nan
        df = pd.read_csv(out_txt, sep=r"\s+")
        s_end = float(df["v(state_out)"].to_numpy()[-1])
        i_max = float(np.max(np.abs(df["i(Vmeas)"].to_numpy())) * 1e6)
        return True, s_end, i_max
    finally:
        cir_path.unlink(missing_ok=True)
        out_txt.unlink(missing_ok=True)


def main() -> None:
    total = 0
    conv = 0

    # 1. Write-1 / Read-Disturb map (P -> AP, pw = 10 ns)
    wls_1 = [0.8, 1.0, 1.2, 1.4, 1.6]
    bls_1 = [0.2, 0.4, 0.6, 0.8, 1.0, 1.2]
    map_w1 = np.zeros((len(wls_1), len(bls_1)))
    for i, wl in enumerate(wls_1):
        for j, bl in enumerate(bls_1):
            ok, s_end, _ = run_1t1mtj_pulse(wl, bl, 0.0, 10.0, state_init=0)
            total += 1
            if ok:
                conv += 1
            map_w1[i, j] = s_end

    # 2. Write-0 map (AP -> P, pw = 10 ns, overcoming source degeneration)
    wls_0 = [1.0, 1.2, 1.4, 1.6, 1.8]
    sls_0 = [0.8, 1.0, 1.2, 1.4, 1.6]
    map_w0 = np.zeros((len(wls_0), len(sls_0)))
    for i, wl in enumerate(wls_0):
        for j, sl in enumerate(sls_0):
            ok, s_end, _ = run_1t1mtj_pulse(wl, 0.0, sl, 10.0, state_init=1)
            total += 1
            if ok:
                conv += 1
            map_w0[i, j] = 1.0 - s_end  # 1.0 means full reset AP -> P

    # 3. Pulse-duration sweep (2 ns to 20 ns)
    pws = [2.0, 4.0, 6.0, 10.0, 15.0, 20.0]
    s_w1_pw, s_w0_pw, s_rd_pw = [], [], []
    for pw in pws:
        ok1, s1, _ = run_1t1mtj_pulse(1.2, 1.0, 0.0, pw, state_init=0)   # Write-1 nominal
        ok0, s0, _ = run_1t1mtj_pulse(1.6, 0.0, 1.2, pw, state_init=1)   # Write-0 boosted WL=1.6V, SL=1.2V
        okr, sr, _ = run_1t1mtj_pulse(1.2, 0.2, 0.0, pw, state_init=0)   # Read (BL=0.2V)
        total += 3
        conv += int(ok1) + int(ok0) + int(okr)
        s_w1_pw.append(s1)
        s_w0_pw.append(s0)
        s_rd_pw.append(sr)

    print(f"=== Day 12: 1T-1MTJ Margin Sweeps ({conv}/{total} converged) ===")
    print("Write-1 (P->AP, 10ns) final state s across WL x BL:")
    print(pd.DataFrame(np.round(map_w1, 3), index=[f"WL={w}V" for w in wls_1], columns=[f"BL={b}V" for b in bls_1]))
    print("\nWrite-0 (AP->P, 10ns) reset fraction (1-s) across WL x SL:")
    print(pd.DataFrame(np.round(map_w0, 3), index=[f"WL={w}V" for w in wls_0], columns=[f"SL={s}V" for s in sls_0]))
    print("\nPulse-duration sweep (2-20 ns):")
    for pw, sw1, sw0, srd in zip(pws, s_w1_pw, s_w0_pw, s_rd_pw):
        print(f"  PW={pw:4.1f}ns | Write-1 s={sw1:.4f} | Write-0(boost) s={sw0:.4f} | Read(0.2V) s={srd:.6f}")

    # Plot 1: 2D Operating Region Maps
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.6))
    im1 = ax1.imshow(map_w1, aspect="auto", origin="lower", cmap="RdYlGn", vmin=0, vmax=1)
    ax1.set_xticks(range(len(bls_1)))
    ax1.set_xticklabels([f"{b:.1f}" for b in bls_1])
    ax1.set_yticks(range(len(wls_1)))
    ax1.set_yticklabels([f"{w:.1f}" for w in wls_1])
    ax1.set_xlabel("Bit-Line Voltage $V_{BL}$ (V)")
    ax1.set_ylabel("Word-Line Voltage $V_{WL}$ (V)")
    ax1.set_title("Write-1 ($P\\rightarrow AP$, 10 ns) & Safe Read Map")
    for i in range(len(wls_1)):
        for j in range(len(bls_1)):
            val = map_w1[i, j]
            lbl = "W1" if val > 0.95 else ("RD" if val < 0.02 else f"{val:.2f}")
            ax1.text(j, i, lbl, ha="center", va="center", fontsize=8, fontweight="bold")
    fig.colorbar(im1, ax=ax1, label="Final State $s$")

    im2 = ax2.imshow(map_w0, aspect="auto", origin="lower", cmap="RdYlGn", vmin=0, vmax=1)
    ax2.set_xticks(range(len(sls_0)))
    ax2.set_xticklabels([f"{s:.1f}" for s in sls_0])
    ax2.set_yticks(range(len(wls_0)))
    ax2.set_yticklabels([f"{w:.1f}" for w in wls_0])
    ax2.set_xlabel("Source-Line Voltage $V_{SL}$ (V)")
    ax2.set_ylabel("Word-Line Voltage $V_{WL}$ (V)")
    ax2.set_title("Write-0 ($AP\\rightarrow P$, 10 ns) Reset Map")
    for i in range(len(wls_0)):
        for j in range(len(sls_0)):
            val = map_w0[i, j]
            lbl = "W0" if val > 0.95 else ("NO" if val < 0.05 else f"{val:.2f}")
            ax2.text(j, i, lbl, ha="center", va="center", fontsize=8, fontweight="bold")
    fig.colorbar(im2, ax=ax2, label="Reset Fraction $(1 - s)$")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "day12_1t1mtj_write_read_regions.png", dpi=150)
    plt.close(fig)

    # Plot 2: Pulse duration margins (2 ns to 20 ns)
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    ax.plot(pws, s_w1_pw, "o-", linewidth=2, label="Write-1 ($V_{WL}=1.2\\,\\mathrm{V}, V_{BL}=1.0\\,\\mathrm{V}$, $P\\rightarrow AP$)")
    ax.plot(pws, s_w0_pw, "s-", linewidth=2, label="Write-0 boosted ($V_{WL}=1.6\\,\\mathrm{V}, V_{SL}=1.2\\,\\mathrm{V}$, $AP\\rightarrow P$)")
    ax.plot(pws, s_rd_pw, "^--", linewidth=2, label="Read ($V_{WL}=1.2\\,\\mathrm{V}, V_{BL}=0.2\\,\\mathrm{V}$, no disturb)")
    ax.set_xlabel("Pulse Duration (ns)")
    ax.set_ylabel("Final State $s$")
    ax.set_title("Day 12: 1T-1MTJ Operating Margins vs. Pulse Duration (2–20 ns)")
    ax.set_ylim(-0.08, 1.08)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "day12_pulse_duration_margins.png", dpi=150)
    plt.close(fig)
    print(f"\nSaved Day 12 figures to {FIG_DIR}")


if __name__ == "__main__":
    main()
