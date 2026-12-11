"""Heat exchanger sizing and rating.

Two methods that must agree with each other:
  * LMTD: Q = U A dT_lm, for a known size.
  * effectiveness-NTU: Q = eps Cmin (Th_in - Tc_in), for a known area.
The test suite drives both and compares the answers.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum


class ExchangerError(ValueError):
    """Raised when the inputs cannot describe a heat exchanger."""


class Flow(str, Enum):
    COUNTER = "counter"
    PARALLEL = "parallel"


def heat_capacity_rate(mass_flow: float, specific_heat: float) -> float:
    """C = m cp, W/K."""
    if mass_flow <= 0:
        raise ExchangerError("mass flow must be positive")
    if specific_heat <= 0:
        raise ExchangerError("specific heat must be positive")
    return mass_flow * specific_heat


def lmtd(dt1: float, dt2: float) -> float:
    """Log mean temperature difference. Handles the equal-endpoint limit."""
    if dt1 <= 0 or dt2 <= 0:
        raise ExchangerError("both terminal differences must be positive")
    if abs(dt1 - dt2) < 1e-12 * max(dt1, dt2):
        return dt1
    return (dt1 - dt2) / math.log(dt1 / dt2)


def effectiveness(ntu: float, capacity_ratio: float, flow: Flow) -> float:
    """Effectiveness for a given NTU and Cr = Cmin/Cmax."""
    if ntu <= 0:
        raise ExchangerError("NTU must be positive")
    if not (0 <= capacity_ratio <= 1):
        raise ExchangerError("the capacity ratio must be between 0 and 1")
    cr = capacity_ratio
    if flow == Flow.COUNTER:
        if abs(1.0 - cr) < 1e-12:
            return ntu / (1.0 + ntu)
        e = math.exp(-ntu * (1.0 - cr))
        return (1.0 - e) / (1.0 - cr * e)
    e = math.exp(-ntu * (1.0 + cr))
    return (1.0 - e) / (1.0 + cr)


def ntu_from_effectiveness(eps: float, capacity_ratio: float, flow: Flow) -> float:
    """Inverse of effectiveness(), used to check the two directions agree."""
    if not (0 < eps < 1):
        raise ExchangerError("effectiveness must be between 0 and 1")
    if not (0 <= capacity_ratio <= 1):
        raise ExchangerError("the capacity ratio must be between 0 and 1")
    cr = capacity_ratio
    if flow == Flow.COUNTER:
        if abs(1.0 - cr) < 1e-12:
            return eps / (1.0 - eps)
        if cr * eps >= 1.0:
            raise ExchangerError("this effectiveness is unreachable in counterflow")
        return math.log((1.0 - cr * eps) / (1.0 - eps)) / (1.0 - cr)
    return -math.log(1.0 - eps * (1.0 + cr)) / (1.0 + cr)


@dataclass
class Result:
    method: str
    flow: Flow
    q: float
    lmtd: float
    ntu: float
    effectiveness: float
    u: float
    area: float
    c_hot: float
    c_cold: float
    c_min: float
    c_max: float
    capacity_ratio: float
    th_in: float
    th_out: float
    tc_in: float
    tc_out: float

    def as_dict(self) -> dict:
        return {
            "method": self.method,
            "flow": self.flow.value,
            "q": self.q,
            "lmtd": self.lmtd,
            "ntu": self.ntu,
            "effectiveness": self.effectiveness,
            "u": self.u,
            "area": self.area,
            "c_hot": self.c_hot,
            "c_cold": self.c_cold,
            "c_min": self.c_min,
            "c_max": self.c_max,
            "capacity_ratio": self.capacity_ratio,
            "th_in": self.th_in,
            "th_out": self.th_out,
            "tc_in": self.tc_in,
            "tc_out": self.tc_out,
        }


def _check_temperatures(th_in: float, tc_in: float, th_out: float, tc_out: float,
                        flow: Flow) -> None:
    if not th_in > tc_in:
        raise ExchangerError("the hot inlet must be hotter than the cold inlet")
    if flow == Flow.COUNTER:
        if not (tc_out < th_in and th_out > tc_in):
            raise ExchangerError("counterflow outlets cross the inlet temperatures")
    else:
        if not (th_out > tc_out):
            raise ExchangerError("parallel flow cannot cool the hot stream below the cold one")


def solve_lmtd(m_hot: float, cp_hot: float, m_cold: float, cp_cold: float,
               th_in: float, tc_in: float, u: float, area: float,
               flow: Flow = Flow.COUNTER) -> Result:
    """Rating: given the size, find Q and the outlet temperatures."""
    c_hot = heat_capacity_rate(m_hot, cp_hot)
    c_cold = heat_capacity_rate(m_cold, cp_cold)
    if u <= 0:
        raise ExchangerError("the overall coefficient must be positive")
    if area <= 0:
        raise ExchangerError("the area must be positive")
    if not th_in > tc_in:
        raise ExchangerError("the hot inlet must be hotter than the cold inlet")

    c_min = min(c_hot, c_cold)
    c_max = max(c_hot, c_cold)
    ntu = u * area / c_min
    eps = effectiveness(ntu, c_min / c_max, flow)
    q = eps * c_min * (th_in - tc_in)
    th_out = th_in - q / c_hot
    tc_out = tc_in + q / c_cold
    _check_temperatures(th_in, tc_in, th_out, tc_out, flow)
    if flow == Flow.COUNTER:
        d1, d2 = th_in - tc_out, th_out - tc_in
    else:
        d1, d2 = th_in - tc_in, th_out - tc_out
    return Result("lmtd", flow, q, lmtd(d1, d2), ntu, eps, u, area, c_hot, c_cold,
                  c_min, c_max, c_min / c_max, th_in, th_out, tc_in, tc_out)


def solve_ntu(m_hot: float, cp_hot: float, m_cold: float, cp_cold: float,
              th_in: float, tc_in: float, th_out: float, tc_out: float,
              u: float, flow: Flow = Flow.COUNTER) -> Result:
    """Sizing: given the four temperatures, find the area needed."""
    c_hot = heat_capacity_rate(m_hot, cp_hot)
    c_cold = heat_capacity_rate(m_cold, cp_cold)
    if u <= 0:
        raise ExchangerError("the overall coefficient must be positive")
    _check_temperatures(th_in, tc_in, th_out, tc_out, flow)

    q_hot = c_hot * (th_in - th_out)
    q_cold = c_cold * (tc_out - tc_in)
    if q_hot <= 0 or q_cold <= 0:
        raise ExchangerError("the outlet temperatures must show heat flowing hot to cold")
    if abs(q_hot - q_cold) > 1e-6 * max(q_hot, q_cold):
        raise ExchangerError(
            f"energy does not balance: hot side {q_hot:.6g} W, cold side {q_cold:.6g} W")
    q = 0.5 * (q_hot + q_cold)
    c_min = min(c_hot, c_cold)
    c_max = max(c_hot, c_cold)
    eps = q / (c_min * (th_in - tc_in))
    if not (0 < eps < 1):
        raise ExchangerError("the effectiveness came out outside (0, 1)")
    ntu = ntu_from_effectiveness(eps, c_min / c_max, flow)
    area = ntu * c_min / u
    if flow == Flow.COUNTER:
        d1, d2 = th_in - tc_out, th_out - tc_in
    else:
        d1, d2 = th_in - tc_in, th_out - tc_out
    return Result("ntu", flow, q, lmtd(d1, d2), ntu, eps, u, area, c_hot, c_cold,
                  c_min, c_max, c_min / c_max, th_in, th_out, tc_in, tc_out)
