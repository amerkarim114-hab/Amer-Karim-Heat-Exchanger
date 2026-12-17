<!-- ak-author -->
<p align="center">
  <a href="https://eng-amer-karim.vercel.app"><img src="author.png" width="88" height="88" alt="Eng. Amer Karim"></a><br>
  <a href="https://eng-amer-karim.vercel.app"><b>Eng. Amer Karim</b> — Senior 2027 · One Day or Day One</a>
</p>

---

# Amer Karim Heat Exchanger

Rating and sizing for heat exchangers, in pure Python: the log mean temperature difference method
when you know the size, and the effectiveness-NTU method when you know the temperatures. Counterflow
and parallel flow, with the energy balance checked on every call.

Built by **Amer Karim**.

- Live page: https://amerkarim114-hab.github.io/Amer-Karim-Heat-Exchanger/
- Source: https://github.com/amerkarim114-hab/Amer-Karim-Heat-Exchanger

## Two modes

```bash
# rating: given the area, find the duty and the outlet temperatures
python -m heatex --m-hot 2 --m-cold 3 --th-in 90 --tc-in 20 --u 500 --area 5

# sizing: given the four temperatures, find the area
python -m heatex --mode size --m-hot 2 --m-cold 3 --th-in 90 --tc-in 20 \
                 --th-out 73.25 --tc-out 31.17 --u 500
```

```
Amer Karim Heat Exchanger
counter flow, lmtd method
heat duty 139.997 kW   LMTD 56.000 K   NTU 0.2990   effectiveness 0.2392
U 500 W/m2K   area 5.0000 m2
hot  90.00 -> 73.25 C   (C = 8360.0 W/K)
cold 20.00 -> 31.16 C   (C = 12540.0 W/K)
Cmin/Cmax = 0.6667
```

`--json` returns the same fields plus `status`. Exit code `0` on success, `2` on bad input.

| Flag | Meaning |
|---|---|
| `--mode` | `rate` (default) or `size` |
| `--flow` | `counter` (default) or `parallel` |
| `--m-hot`, `--cp-hot` | hot mass flow kg/s and specific heat J/kgK |
| `--m-cold`, `--cp-cold` | cold side |
| `--th-in`, `--tc-in` | inlet temperatures, °C |
| `--th-out`, `--tc-out` | outlet temperatures, size mode |
| `--u`, `--area` | overall coefficient W/m²K and area m² |

## Method

```
C = m cp                              capacity rate
Cr = Cmin / Cmax
NTU = U A / Cmin
eps_counter = (1 - e^(-NTU(1-Cr))) / (1 - Cr e^(-NTU(1-Cr)))      Cr < 1
eps_counter = NTU / (1 + NTU)                                     Cr = 1
eps_parallel = (1 - e^(-NTU(1+Cr))) / (1 + Cr)

Q = eps Cmin (Th_in - Tc_in)
Th_out = Th_in - Q/Ch        Tc_out = Tc_in + Q/Cc
```

Rating goes the other way: from the four temperatures it takes `Q`, then `eps`, then inverts the
effectiveness formula for NTU and finally `A = NTU Cmin / U`. The test suite drives rating then
sizing and requires the area to come back to `1e-9`.

The `Cr = 1` counterflow case has its own closed form so the code never divides by zero at the
singular point, and parallel flow is capped at `1/(1+Cr)` by construction, which the tests assert.

## What it refuses

- A hot inlet that is not hotter than the cold inlet.
- Outlet temperatures that would have heat flowing cold to hot.
- An energy imbalance above `1e-6` relative: if the hot side gives up 157.5 kW and the cold side
  takes 177.7 kW, one of the four numbers is wrong and averaging them would hide it.
- Zero or negative flow, specific heat, area or overall coefficient.

## Tests

`python -m pytest -q` runs 20 tests: the LMTD formula and its equal-endpoint limit, effectiveness
limits for both flow arrangements, counterflow beating parallel at every NTU and Cr, the inverse
round trip over 32 combinations, monotonicity, a hand-checked rating case (140.0 kW, 56.0 K LMTD),
the LMTD identity `U A LMTD = Q`, sizing inverting rating over six combinations, the effect of area,
the parallel-versus-counterflow duty gap, the `Cr = 1` closed form, and every error path plus the CLI
including its JSON payloads.

CI runs the suite on Python 3.10-3.13, checks the rating/sizing round trip, validates the CLI JSON,
checks that an unbalanced set of temperatures is refused, and regenerates the demo data.

## The live page

`index.html` reads `demo_data.json`, written by `tools/gen_demo.py`: five cases (water-water
counterflow, the same unit in parallel, an oil cooler sized from its outlets, an air-cooled radiator,
and a balanced-capacity unit) plus six effectiveness curves from NTU = 0.125 to 5.

## Limits

- Steady state, single phase, no phase change, no fouling factor, no wall resistance model beyond
  the supplied `U`.
- Counterflow and parallel flow only: no crossflow or shell-and-tube arrangements, no correction
  factor `F`.
- Constant specific heats.

## License

MIT, Copyright (c) 2026 Amer Karim. See [LICENSE](LICENSE).
