"""Tests for the heat exchanger core."""
import math

import pytest

from heatex import (ExchangerError, Flow, effectiveness, heat_capacity_rate, lmtd,
                    ntu_from_effectiveness, solve_lmtd, solve_ntu)


def test_heat_capacity_rate():
    assert heat_capacity_rate(2.0, 4180.0) == pytest.approx(8360.0)
    with pytest.raises(ExchangerError):
        heat_capacity_rate(0.0, 4180.0)
    with pytest.raises(ExchangerError):
        heat_capacity_rate(1.0, 0.0)


def test_lmtd_formula_and_limit():
    # (60 - 40)/ln(60/40)
    assert lmtd(60.0, 40.0) == pytest.approx(20.0 / math.log(1.5), rel=1e-12)
    # equal ends: the limit is the common value, not a division by zero
    assert lmtd(50.0, 50.0) == pytest.approx(50.0)
    with pytest.raises(ExchangerError):
        lmtd(0.0, 10.0)
    with pytest.raises(ExchangerError):
        lmtd(-1.0, 10.0)


def test_effectiveness_limits():
    # As NTU grows, counterflow approaches 1 and parallel flow approaches 1/(1+Cr).
    for flow, ceiling in ((Flow.COUNTER, 1.0), (Flow.PARALLEL, 1.0 / 1.5)):
        assert effectiveness(1e-6, 0.5, flow) < 1e-5
        assert effectiveness(60.0, 0.5, flow) == pytest.approx(ceiling, abs=1e-6)
    # Cr = 1 counterflow has the closed form NTU/(1+NTU)
    assert effectiveness(2.0, 1.0, Flow.COUNTER) == pytest.approx(2.0 / 3.0)
    assert effectiveness(2.0, 1.0, Flow.PARALLEL) == pytest.approx((1 - math.exp(-4)) / 2)


def test_counterflow_beats_parallel():
    for ntu in (0.5, 1.0, 2.0, 4.0):
        for cr in (0.2, 0.5, 1.0):
            assert effectiveness(ntu, cr, Flow.COUNTER) > effectiveness(ntu, cr, Flow.PARALLEL)


def test_effectiveness_inverse_round_trip():
    for flow in (Flow.COUNTER, Flow.PARALLEL):
        for ntu in (0.1, 0.7, 1.5, 3.0):
            for cr in (0.0, 0.3, 0.75, 1.0):
                eps = effectiveness(ntu, cr, flow)
                assert ntu_from_effectiveness(eps, cr, flow) == pytest.approx(ntu, rel=1e-9)


def test_effectiveness_monotonic_in_ntu():
    previous = 0.0
    for ntu in (0.1, 0.5, 1.0, 2.0, 5.0):
        e = effectiveness(ntu, 0.6, Flow.COUNTER)
        assert e > previous
        previous = e


def test_effectiveness_validation():
    with pytest.raises(ExchangerError):
        effectiveness(0.0, 0.5, Flow.COUNTER)
    with pytest.raises(ExchangerError):
        effectiveness(1.0, 1.5, Flow.COUNTER)
    with pytest.raises(ExchangerError):
        ntu_from_effectiveness(1.0, 0.5, Flow.COUNTER)
    with pytest.raises(ExchangerError):
        ntu_from_effectiveness(0.5, -0.1, Flow.COUNTER)


def test_rating_example_by_hand():
    # 2 kg/s hot water 90 C, 3 kg/s cold water 20 C, U 500, A 5 m2, counterflow
    r = solve_lmtd(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 500.0, 5.0)
    assert r.q == pytest.approx(139996.6, abs=1.0)
    assert r.ntu == pytest.approx(500.0 * 5.0 / 8360.0, rel=1e-12)
    assert r.effectiveness == pytest.approx(r.q / (8360.0 * 70.0), rel=1e-12)
    # energy balance on both sides
    assert r.c_hot * (r.th_in - r.th_out) == pytest.approx(r.q, rel=1e-12)
    assert r.c_cold * (r.tc_out - r.tc_in) == pytest.approx(r.q, rel=1e-12)
    # LMTD times U times A must reproduce the duty
    assert r.u * r.area * r.lmtd == pytest.approx(r.q, rel=1e-12)


def test_sizing_inverts_rating():
    for flow in (Flow.COUNTER, Flow.PARALLEL):
        for area in (1.0, 5.0, 20.0):
            r = solve_lmtd(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 500.0, area, flow)
            s = solve_ntu(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0,
                          r.th_out, r.tc_out, 500.0, flow)
            assert s.area == pytest.approx(area, rel=1e-9)
            assert s.q == pytest.approx(r.q, rel=1e-9)
            assert s.ntu == pytest.approx(r.ntu, rel=1e-9)


def test_bigger_area_transfers_more_heat():
    duties = [solve_lmtd(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 500.0, a).q
              for a in (1.0, 2.0, 5.0, 10.0, 40.0)]
    assert duties == sorted(duties)
    # the duty is bounded by Cmin (Th_in - Tc_in)
    assert duties[-1] < 8360.0 * 70.0


def test_parallel_flow_transfers_less_than_counterflow():
    counter = solve_lmtd(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 500.0, 5.0, Flow.COUNTER)
    parallel = solve_lmtd(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 500.0, 5.0, Flow.PARALLEL)
    assert parallel.q < counter.q
    assert parallel.th_out > counter.th_out


def test_equal_capacity_ratio_counterflow():
    r = solve_lmtd(2.0, 4180.0, 2.0, 4180.0, 90.0, 20.0, 500.0, 5.0)
    assert r.capacity_ratio == pytest.approx(1.0)
    assert r.effectiveness == pytest.approx(r.ntu / (1.0 + r.ntu))


def test_rating_validation():
    with pytest.raises(ExchangerError):
        solve_lmtd(0.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 500.0, 5.0)
    with pytest.raises(ExchangerError):
        solve_lmtd(2.0, 4180.0, 3.0, 4180.0, 20.0, 90.0, 500.0, 5.0)
    with pytest.raises(ExchangerError):
        solve_lmtd(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 0.0, 5.0)
    with pytest.raises(ExchangerError):
        solve_lmtd(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 500.0, 0.0)


def test_sizing_validation():
    with pytest.raises(ExchangerError):
        # energy does not balance: hot side 40 kW, cold side 60 kW
        solve_ntu(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 85.0, 24.78, 500.0)
    with pytest.raises(ExchangerError):
        # hot outlet above the hot inlet
        solve_ntu(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 95.0, 20.0, 500.0)
    with pytest.raises(ExchangerError):
        solve_ntu(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 85.0, 22.0, 0.0)


def test_result_serialises():
    r = solve_lmtd(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 500.0, 5.0)
    d = r.as_dict()
    assert d["flow"] == "counter"
    assert d["method"] == "lmtd"
    assert d["q"] == pytest.approx(r.q)
    assert set(d) >= {"q", "lmtd", "ntu", "effectiveness", "area", "th_out", "tc_out"}
