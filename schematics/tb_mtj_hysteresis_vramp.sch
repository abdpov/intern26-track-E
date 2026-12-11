v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
C {mtj_behav.sym} 160 -40 0 0 {name=Xmtj RP=2500 TMR0=1.5 Vh=0.5 state_init=0 dyn=1 Ic_p2ap=100u Ic_ap2p=-80u tau_sw=0.5n k_i=40}
C {devices/vsource.sym} -80 -40 0 0 {name=Vbias value="PWL(0 -0.6 500n 0.6 1000n -0.6)"}
C {devices/vsource.sym} 40 -120 3 0 {name=Vmeas value=0}
C {devices/gnd.sym} -80 -10 0 0 {name=g1}
C {devices/gnd.sym} 160 0 0 0 {name=g2}
C {devices/lab_pin.sym} 160 -80 0 0 {name=l1 sig_type=std_logic lab=vp}
C {devices/lab_pin.sym} -40 -120 0 0 {name=l2 sig_type=std_logic lab=v_src}
N -80 -70 -80 -120 {}
N -80 -120 10 -120 {}
N 70 -120 160 -120 {}
N 160 -120 160 -80 {}
C {devices/code_shown.sym} 260 -140 0 0 {name=SIM_CTRL only_toplevel=false value=".include ../models/mtj_behav.lib
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran 0.5n 1000n uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata ../data/sim_hysteresis_vramp_xschem.txt v(vp) i(Vmeas) v(Xmtj.s) v(Xmtj.r_eff)
quit
.endc"}
