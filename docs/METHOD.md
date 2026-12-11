# Method

## Capacity rates and the ratio

```
C_hot = m_hot cp_hot          C_cold = m_cold cp_cold
Cmin = min(C_hot, C_cold)     Cmax = max(C_hot, C_cold)
Cr = Cmin / Cmax
```

## Effectiveness from NTU

Counterflow:

```
Cr < 1 :  eps = (1 - e^(-NTU (1 - Cr))) / (1 - Cr e^(-NTU (1 - Cr)))
Cr = 1 :  eps = NTU / (1 + NTU)
```

Parallel flow:

```
eps = (1 - e^(-NTU (1 + Cr))) / (1 + Cr)
```

As NTU grows, counterflow approaches 1 and parallel flow approaches `1/(1+Cr)`. That ceiling is why
parallel flow can never match counterflow, and the tests assert it at NTU = 60.

## Inverse

Sizing needs NTU from eps:

```
counter, Cr < 1 :  NTU = ln((1 - Cr eps)/(1 - eps)) / (1 - Cr)
counter, Cr = 1 :  NTU = eps / (1 - eps)
parallel        :  NTU = -ln(1 - eps (1 + Cr)) / (1 + Cr)
```

If `Cr eps >= 1` in counterflow the requested effectiveness is unreachable, and the solver raises
instead of returning a negative logarithm.

## Rating (LMTD)

```
dT1, dT2 = terminal differences at the two ends (counterflow: Th_in - Tc_out and Th_out - Tc_in)
LMTD = (dT1 - dT2) / ln(dT1/dT2),  or dT1 when the two ends are equal
Q = U A LMTD
```

The solver computes the duty from the effectiveness method and then reports the LMTD that the same
duty implies, so the identity `U A LMTD = Q` holds to machine precision. That identity is asserted
in `test_rating_example_by_hand`; a mismatch would mean the two methods disagree, which is exactly
what a reader cannot check by eye.

## Energy balance

Both sides must agree:

```
Q_hot = C_hot (Th_in - Th_out)        Q_cold = C_cold (Tc_out - Tc_in)
|Q_hot - Q_cold| <= 1e-6 max(Q_hot, Q_cold)
```

The tolerance is tight on purpose. In a design question the four temperatures are usually read off
instruments or specified by a client, and a 10 % imbalance means one of them is wrong; averaging
would produce a confident answer to the wrong question.

## Worked example

Water-water, counterflow: hot 2 kg/s at 90 °C, cold 3 kg/s at 20 °C, `U = 500 W/m²K`, `A = 5 m²`.

```
C_hot = 8360 W/K     C_cold = 12540 W/K     Cmin = 8360     Cr = 0.6667
NTU = 500 * 5 / 8360 = 0.2990
eps = (1 - e^(-0.2990*0.3333)) / (1 - 0.6667 e^(-0.2990*0.3333)) = 0.2392
Q = 0.2392 * 8360 * 70 = 139 997 W
Th_out = 90 - 139997/8360 = 73.25 C
Tc_out = 20 + 139997/12540 = 31.16 C
dT1 = 90 - 31.16 = 58.84     dT2 = 73.25 - 20 = 53.25
LMTD = (58.84 - 53.25)/ln(58.84/53.25) = 56.00 K
U A LMTD = 500 * 5 * 56.00 = 140 000 W   (matches Q)
```

Every number in that walk-through is asserted by the test suite.
