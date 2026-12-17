v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
C {mtj_dyn.sym} 120 -60 0 0 {name=Xmtj RP=2500 TMR0=1.5 Vh=0.5 state_init=0 Ic_p2ap=100u Ic_ap2p=-80u tau0=0.5n Cmtj=2f}
C {devices/nmos4.sym} 100 60 0 0 {name=M1 model=nmos_acc w=0.5u l=0.1u m=1}
C {devices/vsource.sym} -120 -100 0 0 {name=Vbl value="PWL(0 0 2n 0 2.05n 1.0 12n 1.0 12.05n 0 28n 0)"}
C {devices/vsource.sym} -120 60 0 0 {name=Vwl value="PWL(0 0 2n 0 2.05n 1.2 12n 1.2 12.05n 0 16n 0 16.05n 1.2 26n 1.2 26.05n 0 28n 0)"}
C {devices/vsource.sym} 220 120 0 0 {name=Vsl value="PWL(0 0 16n 0 16.05n 1.0 26n 1.0 26.05n 0 28n 0)"}
C {devices/vsource.sym} 0 -130 3 0 {name=Vmeas value=0}
C {devices/gnd.sym} -120 -70 0 0 {name=g1}
C {devices/gnd.sym} -120 90 0 0 {name=g2}
C {devices/gnd.sym} 220 150 0 0 {name=g3}
C {devices/gnd.sym} 160 60 0 0 {name=g4}
C {devices/lab_pin.sym} 120 -100 0 0 {name=l_bl sig_type=std_logic lab=bl}
C {devices/lab_pin.sym} 120 0 0 0 {name=l_mid sig_type=std_logic lab=mid}
C {devices/lab_pin.sym} 160 -60 0 0 {name=l_s sig_type=std_logic lab=state_out}
C {devices/lab_pin.sym} -60 60 0 0 {name=l_wl sig_type=std_logic lab=wl}
C {devices/lab_pin.sym} 160 90 0 0 {name=l_sl sig_type=std_logic lab=sl}
N -120 -130 -30 -130 {}
N 30 -130 120 -130 {}
N 120 -130 120 -100 {}
N 120 -20 120 30 {}
N -120 30 -120 60 {}
N -120 30 -60 30 {}
N -60 30 -60 60 {}
N -60 60 80 60 {}
N 120 60 160 60 {}
N 120 90 220 90 {}
C {devices/code_shown.sym} 260 -140 0 0 {name=SIM_CTRL only_toplevel=false value=".include ../models/mtj_behav.lib
.include ../models/nmos_access.lib
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran 0.02n 28n uic
.control
run
set wr_vecnames
set wr_singlescale
wrdata ../data/sim_day11_1t1mtj.txt v(bl) v(wl) v(sl) v(mid) i(Vmeas) v(state_out) v(Xmtj.r_eff)
quit
.endc"}
