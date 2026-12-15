v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
C {mtj_dyn.sym} 120 -40 0 0 {name=Xmtj_base RP=2500 TMR0=1.5 Vh=0.5 state_init=0 Ic_p2ap=100u Ic_ap2p=-80u tau0=0.5n Cmtj=2f}
C {devices/isource.sym} -40 -40 2 0 {name=Ibias1 value="PWL(0 0 2n 0 2.05n 130u 8n 130u 8.05n 0 14n 0)"}
C {devices/gnd.sym} -40 -10 0 0 {name=g1}
C {devices/gnd.sym} 120 0 0 0 {name=g2}
C {devices/lab_pin.sym} 120 -80 0 0 {name=l1 sig_type=std_logic lab=vp1}
C {devices/lab_pin.sym} 160 -40 0 0 {name=l2 sig_type=std_logic lab=s1}
N -40 -70 -40 -100 {}
N -40 -100 120 -100 {}
N 120 -100 120 -80 {}

C {mtj_dyn.sym} 120 140 0 0 {name=Xmtj_fast RP=4000 TMR0=2.0 Vh=0.6 state_init=0 Ic_p2ap=70u Ic_ap2p=-55u tau0=0.3n Cmtj=3f}
C {devices/isource.sym} -40 140 2 0 {name=Ibias2 value="PWL(0 0 2n 0 2.05n 130u 8n 130u 8.05n 0 14n 0)"}
C {devices/gnd.sym} -40 170 0 0 {name=g3}
C {devices/gnd.sym} 120 180 0 0 {name=g4}
C {devices/lab_pin.sym} 120 100 0 0 {name=l3 sig_type=std_logic lab=vp2}
C {devices/lab_pin.sym} 160 140 0 0 {name=l4 sig_type=std_logic lab=s2}
N -40 110 -40 80 {}
N -40 80 120 80 {}
N 120 80 120 100 {}

C {devices/code_shown.sym} 260 -120 0 0 {name=SIM_CTRL only_toplevel=false value=".include ../models/mtj_behav.lib
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran 0.02n 14n uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata ../data/sim_day10_xschem_param.txt v(vp1) v(s1) v(vp2) v(s2)
quit
.endc"}
