#!/usr/bin/env python3
"""Builds demo_data.json for the live page from the real solver."""
import json
import pathlib
import sys
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from heatex import Flow, effectiveness, solve_lmtd, solve_ntu  # noqa: E402


def main():
    cases = []

    r = solve_lmtd(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 500.0, 5.0, Flow.COUNTER)
    cases.append({
        "name": "Water to water, counterflow",
        "arabic": "ماء مع ماء، تيار متعاكس",
        "note": "2 kg/s of water at 90 C against 3 kg/s at 20 C, U = 500 W/m2K, 5 m2. "
                "The duty is limited by the smaller capacity rate, and the LMTD check "
                "reproduces the duty exactly.",
        "result": r.as_dict(),
    })

    p = solve_lmtd(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 500.0, 5.0, Flow.PARALLEL)
    cases.append({
        "name": "Same unit, parallel flow",
        "arabic": "نفس الوحدة، تيار متوازي",
        "note": "Parallel flow with the same area transfers less heat and leaves the hot stream "
                "hotter: the effectiveness ceiling is 1/(1+Cr) instead of 1.",
        "result": p.as_dict(),
    })

    q = 1.5 * 2100.0 * (120.0 - 70.0)
    tc_out = 25.0 + q / (2.5 * 4180.0)
    s = solve_ntu(1.5, 2100.0, 2.5, 4180.0, 120.0, 25.0, 70.0, tc_out, 350.0, Flow.COUNTER)
    cases.append({
        "name": "Oil cooler, sized from the outlets",
        "arabic": "مبرد زيت، حساب المساحة من درجات الحرارة",
        "note": "Given the four temperatures, the solver finds the area: oil 1.5 kg/s from 120 to "
                "70 C against water 2.5 kg/s from 25 to 40.1 C. The energy balance is checked first, "
                "so an impossible set of temperatures is refused rather than averaged.",
        "result": s.as_dict(),
    })

    q = 0.8 * 1005.0 * (80.0 - 35.0)
    tc_out = 15.0 + q / (1.2 * 4180.0)
    s = solve_ntu(0.8, 1005.0, 1.2, 4180.0, 80.0, 15.0, 35.0, tc_out, 60.0, Flow.COUNTER)
    cases.append({
        "name": "Air cooled radiator",
        "arabic": "رادياتير مبرد بالهواء",
        "note": "Air has a small heat capacity rate, so Cr is far from 1 and the unit is efficient "
                "per unit of NTU. A low U means a large area is needed.",
        "result": s.as_dict(),
    })

    e = solve_lmtd(2.0, 4180.0, 2.0, 4180.0, 90.0, 20.0, 500.0, 5.0, Flow.COUNTER)
    cases.append({
        "name": "Balanced capacity rates",
        "arabic": "معدلات سعة متساوية",
        "note": "With Cmin = Cmax the counterflow effectiveness is exactly NTU/(1+NTU), which is "
                "the closed form the solver uses instead of dividing by zero.",
        "result": e.as_dict(),
    })

    curves = []
    for flow in (Flow.COUNTER, Flow.PARALLEL):
        for cr in (0.0, 0.5, 1.0):
            points = []
            for step in range(1, 41):
                ntu = step * 0.125
                points.append({"ntu": round(ntu, 4),
                               "eps": round(effectiveness(ntu, cr, flow), 6)})
            curves.append({"flow": flow.value, "cr": cr, "points": points})

    payload = {
        "project": "Amer Karim Heat Exchanger",
        "generated_by": "tools/gen_demo.py",
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "source": "heatex.core.solve_lmtd / solve_ntu (Python)",
        "cases": cases,
        "curves": curves,
    }
    out = ROOT / "demo_data.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out.name}: {len(cases)} cases, {len(curves)} curves")


if __name__ == "__main__":
    main()
