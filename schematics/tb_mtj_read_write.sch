v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
C {mtj_behav.sym} 160 -40 0 0 {name=Xmtj RP=2500 TMR0=1.5 Vh=0.5 state_init=0 dyn=1 Ic_p2ap=100u Ic_ap2p=-80u tau_sw=0.5n k_i=40}
C {devices/isource.sym} -80 -40 2 0 {name=Ibias value="PWL(0n 0u 10n 0u 10.2n 20u 19.8n 20u 20n 0u 30n 0u 30.2n 130u 39.8n 130u 40n 0u 50n 0u 50.2n 20u 59.8n 20u 60n 0u 70n 0u 70.2n -110u 79.8n -110u 80n 0u 90n 0u 90.2n 20u 99.8n 20u 100n 0u 110n 0u)"}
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
.tran 0.1n 110n uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata ../data/sim_read_write_xschem.txt v(vp) i(Vmeas) v(Xmtj.s) v(Xmtj.r_eff)
quit
.endc"}
