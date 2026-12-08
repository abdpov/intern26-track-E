# Baseline MTJ Parameters (Literature Reference)

## 1. Electrical & Magnetoresistance Parameters
- **R_P** (Parallel state resistance): `2.5 kOhm`
- **R_AP0** (Anti-parallel resistance at V = 0): `6.25 kOhm`
- **TMR_0** (Zero-bias Tunnel Magnetoresistance): `1.5` (150%)
- **V_h** (Half-maximum TMR bias voltage): `0.5 V`

## 2. Bias Dependence Equation
$$\text{TMR}(V) = \frac{\text{TMR}_0}{1 + (V / V_h)^2}$$
$$R_{AP}(V) = R_P \cdot (1 + \text{TMR}(V))$$

## 3. Threshold Switching Currents
- **I_c (P -> AP)**: `+100 uA`
- **I_c (AP -> P)**: `-80 uA`
