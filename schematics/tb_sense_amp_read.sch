v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
C {devices/vsource.sym} -240 -80 0 0 {name=Vbl value="PWL(0 0 1n 0 1.05n 0.20 11n 0.20 11.05n 0 12n 0)"}
C {devices/vsource.sym} -240 60 0 0 {name=Vwl value="PWL(0 0 1n 0 1.05n 1.20 11n 1.20 11.05n 0 12n 0)"}
C {devices/gnd.sym} -240 -50 0 0 {name=g1}
C {devices/gnd.sym} -240 90 0 0 {name=g2}
C {devices/lab_pin.sym} -240 -110 0 0 {name=l_bl sig_type=std_logic lab=bl_src}
C {devices/lab_pin.sym} -240 30 0 0 {name=l_wl sig_type=std_logic lab=wl}

C {mtj_dyn.sym} -40 -40 0 0 {name=Xmtj_p RP=2500 TMR0=1.5 Vh=0.5 state_init=0 Ic_p2ap=100u Ic_ap2p=-80u tau0=0.5n Cmtj=2f}
C {devices/nmos4.sym} -60 60 0 0 {name=Mp model=nmos_acc w=0.5u l=0.1u m=1}
C {devices/gnd.sym} -40 90 0 0 {name=g3}
C {devices/gnd.sym} 0 60 0 0 {name=g4}
C {devices/lab_pin.sym} -40 -80 0 0 {name=lp1 sig_type=std_logic lab=bl_src}
C {devices/lab_pin.sym} 0 -40 0 0 {name=lp2 sig_type=std_logic lab=s_p}
C {devices/lab_pin.sym} -80 60 0 0 {name=lp3 sig_type=std_logic lab=wl}
N -40 0 -40 30 {}
N -40 60 0 60 {}

C {mtj_dyn.sym} 120 -40 0 0 {name=Xmtj_ap RP=2500 TMR0=1.5 Vh=0.5 state_init=1 Ic_p2ap=100u Ic_ap2p=-80u tau0=0.5n Cmtj=2f}
C {devices/nmos4.sym} 100 60 0 0 {name=Map model=nmos_acc w=0.5u l=0.1u m=1}
C {devices/gnd.sym} 120 90 0 0 {name=g5}
C {devices/gnd.sym} 160 60 0 0 {name=g6}
C {devices/lab_pin.sym} 120 -80 0 0 {name=lap1 sig_type=std_logic lab=bl_src}
C {devices/lab_pin.sym} 160 -40 0 0 {name=lap2 sig_type=std_logic lab=s_ap}
C {devices/lab_pin.sym} 80 60 0 0 {name=lap3 sig_type=std_logic lab=wl}
N 120 0 120 30 {}
N 120 60 160 60 {}

C {devices/res.sym} 280 -40 0 0 {name=Rref value=4375}
C {devices/nmos4.sym} 260 60 0 0 {name=Mref model=nmos_acc w=0.5u l=0.1u m=1}
C {devices/gnd.sym} 280 90 0 0 {name=g7}
C {devices/gnd.sym} 320 60 0 0 {name=g8}
C {devices/lab_pin.sym} 280 -70 0 0 {name=lr1 sig_type=std_logic lab=bl_src}
C {devices/lab_pin.sym} 240 60 0 0 {name=lr2 sig_type=std_logic lab=wl}
N 280 -10 280 30 {}
N 280 60 320 60 {}

C {devices/code_shown.sym} 380 -120 0 0 {name=SIM_CTRL only_toplevel=false value=".include ../models/mtj_behav.lib
.include ../models/nmos_access.lib
.options reltol=1e-6 abstol=1e-12 vntol=1e-9 method=gear
.tran 0.05n 12n uic
.control
run
quit
.endc"}
