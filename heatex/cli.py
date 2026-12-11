"""Command line interface for Amer Karim Heat Exchanger."""
from __future__ import annotations

import argparse
import json
import sys

from .core import ExchangerError, Flow, solve_lmtd, solve_ntu


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="heatex",
        description="Amer Karim Heat Exchanger - LMTD and effectiveness-NTU",
    )
    p.add_argument("--mode", default="rate", choices=["rate", "size"],
                   help="rate: given the area, find Q. size: given the outlets, find the area")
    p.add_argument("--flow", default="counter", choices=["counter", "parallel"])
    p.add_argument("--m-hot", type=float, required=True, help="hot mass flow, kg/s")
    p.add_argument("--cp-hot", type=float, default=4180.0, help="hot specific heat, J/kgK")
    p.add_argument("--m-cold", type=float, required=True, help="cold mass flow, kg/s")
    p.add_argument("--cp-cold", type=float, default=4180.0, help="cold specific heat, J/kgK")
    p.add_argument("--th-in", type=float, required=True, help="hot inlet temperature, C")
    p.add_argument("--tc-in", type=float, required=True, help="cold inlet temperature, C")
    p.add_argument("--th-out", type=float, help="hot outlet temperature, C (size mode)")
    p.add_argument("--tc-out", type=float, help="cold outlet temperature, C (size mode)")
    p.add_argument("--u", type=float, default=500.0, help="overall coefficient, W/m2K")
    p.add_argument("--area", type=float, help="area, m2 (rate mode)")
    p.add_argument("--json", action="store_true", help="machine readable output")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    flow = Flow(args.flow)
    try:
        if args.mode == "rate":
            if args.area is None:
                print("error: --area is required in rate mode", file=sys.stderr)
                return 2
            r = solve_lmtd(args.m_hot, args.cp_hot, args.m_cold, args.cp_cold,
                           args.th_in, args.tc_in, args.u, args.area, flow)
        else:
            if args.th_out is None or args.tc_out is None:
                print("error: --th-out and --tc-out are required in size mode", file=sys.stderr)
                return 2
            r = solve_ntu(args.m_hot, args.cp_hot, args.m_cold, args.cp_cold,
                          args.th_in, args.tc_in, args.th_out, args.tc_out, args.u, flow)
    except ExchangerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        if args.json:
            print(json.dumps({"status": "error", "message": str(exc)}))
        return 2

    payload = {"status": "ok", **r.as_dict()}
    if args.json:
        print(json.dumps(payload))
        return 0
    print("Amer Karim Heat Exchanger")
    print(f"{r.flow.value} flow, {r.method} method")
    print(f"heat duty {r.q/1000:.3f} kW   LMTD {r.lmtd:.3f} K   NTU {r.ntu:.4f}   "
          f"effectiveness {r.effectiveness:.4f}")
    print(f"U {r.u:g} W/m2K   area {r.area:.4f} m2")
    print(f"hot  {r.th_in:.2f} -> {r.th_out:.2f} C   (C = {r.c_hot:.1f} W/K)")
    print(f"cold {r.tc_in:.2f} -> {r.tc_out:.2f} C   (C = {r.c_cold:.1f} W/K)")
    print(f"Cmin/Cmax = {r.capacity_ratio:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
